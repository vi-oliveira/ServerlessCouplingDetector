from __future__ import annotations

import base64
import concurrent.futures
import os
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

try:
    from .ProviderKeywordsDict import PROVIDER_KEYWORDS
    from .constants import PROVIDER_ALIASES, IGNORED_DIRS
    from .models import RepoFile
except ImportError:
    from ProviderKeywordsDict import PROVIDER_KEYWORDS
    from constants import PROVIDER_ALIASES, IGNORED_DIRS
    from models import RepoFile

SCRIPT_DIR = Path(__file__).resolve().parent
PARENT_ENV_PATH = SCRIPT_DIR.parent / ".env"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

def load_github_token() -> str:
    """Loads GITHUB_TOKEN from ../.env (parent folder) or environment variables."""
    if PARENT_ENV_PATH.exists():
        if load_dotenv is not None:
            load_dotenv(dotenv_path=PARENT_ENV_PATH, override=False)
        else:
            for raw_line in PARENT_ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val

    for env_key in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_PAT"):
        token = os.environ.get(env_key, "").strip()
        if token:
            return token

    raise RuntimeError(
        f"GitHub token not found. Set GITHUB_TOKEN in '{PARENT_ENV_PATH}' or in your environment."
    )


def normalize_provider(provider_input: str) -> str:
    """Maps user-supplied provider names to keys in PROVIDER_KEYWORDS."""
    cleaned = provider_input.strip()
    upper_key = cleaned.upper().replace("-", "_").replace(" ", "_")
    if upper_key in PROVIDER_KEYWORDS:
        return upper_key
    alias_hit = PROVIDER_ALIASES.get(cleaned.lower())
    if alias_hit and alias_hit in PROVIDER_KEYWORDS:
        return alias_hit
    valid = ", ".join(PROVIDER_KEYWORDS.keys())
    raise ValueError(f"Unsupported provider '{provider_input}'. Valid options: {valid}")


def parse_github_url(repo_url: str) -> Tuple[str, str, Optional[str]]:
    """Extracts (owner, repo, optional_ref) from a GitHub repository URL."""
    parsed = urlparse(repo_url.strip())
    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise ValueError(f"Invalid GitHub URL: {repo_url}")
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"Could not extract owner and repository from URL: {repo_url}")
    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    branch_ref: Optional[str] = None
    if len(parts) >= 4 and parts[2] in {"tree", "blob"}:
        branch_ref = "/".join(parts[3:])
    return owner, repo, branch_ref


# =============================================================================
# GITHUB REST API CLIENT (NO CLONING)
# =============================================================================


class GitHubRepoClient:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: str, owner: str, repo: str) -> None:
        self.owner = owner
        self.repo = repo
        self.session = requests.Session()
        retry = Retry(
            total=4,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
        self.session.mount("https://", adapter)
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "Serverless-Coupling-Research-Analyzer/1.0",
            }
        )

    def _get_json(self, url: str, params: Optional[dict] = None) -> dict:
        resp = self.session.get(url, params=params, timeout=30)
        if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
            raise RuntimeError("GitHub API rate limit exceeded. Wait for reset or use another token.")
        resp.raise_for_status()
        return resp.json()

    def resolve_commit_sha(self, branch_ref: Optional[str] = None) -> str:
        """Resolves the exact commit SHA for permalink generation."""
        if not branch_ref:
            repo_meta = self._get_json(f"{self.BASE_URL}/repos/{self.owner}/{self.repo}")
            branch_ref = repo_meta["default_branch"]
        commit_data = self._get_json(
            f"{self.BASE_URL}/repos/{self.owner}/{self.repo}/commits/{branch_ref}"
        )
        return commit_data["sha"]

    def list_repo_files(self, commit_sha: str) -> List[RepoFile]:
        """Fetches the full recursive file tree at commit_sha without cloning."""
        tree_data = self._get_json(
            f"{self.BASE_URL}/repos/{self.owner}/{self.repo}/git/trees/{commit_sha}",
            params={"recursive": "1"},
        )
        files: List[RepoFile] = []
        for item in tree_data.get("tree", []):
            if item.get("type") != "blob":
                continue
            path = item["path"]
            parts = set(Path(path).parts[:-1])
            if parts & IGNORED_DIRS:
                continue
            size = int(item.get("size", 0))
            if size == 0 or size > 1_000_000:
                continue
            rf = RepoFile(path=path, sha=item["sha"], size=size)
            if rf.is_code or rf.is_config_or_iac:
                files.append(rf)
        return files

    def fetch_file_content(self, repo_file: RepoFile) -> str:
        """Downloads and decodes a single file blob via Git Blobs API."""
        if repo_file.content:
            return repo_file.content
        blob_data = self._get_json(
            f"{self.BASE_URL}/repos/{self.owner}/{self.repo}/git/blobs/{repo_file.sha}"
        )
        encoding = blob_data.get("encoding", "")
        raw_content = blob_data.get("content", "")
        if encoding == "base64":
            decoded = base64.b64decode(raw_content).decode("utf-8", errors="replace")
        else:
            decoded = raw_content
        repo_file.content = decoded
        return decoded

    def fetch_files_parallel(self, files: List[RepoFile], max_workers: int = 8) -> None:
        """Fetches content for a batch of repository files concurrently."""
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.fetch_file_content, rf): rf for rf in files}
            for future in concurrent.futures.as_completed(futures):
                try:
                    future.result()
                except Exception as exc:
                    rf = futures[future]
                    print(f"[WARN] Failed to fetch {rf.path}: {exc}", file=sys.stderr)



