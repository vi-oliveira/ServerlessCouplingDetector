from __future__ import annotations

import base64
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urlparse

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
DEFAULT_CACHE_DIR = SCRIPT_DIR.parent / ".coupling_cache" / "repos"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


def _handle_remove_readonly(func, path, exc_info) -> None:
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        func(path)
    except OSError:
        pass


def _remove_tree(path: Optional[Path]) -> None:
    if path is None or not path.exists():
        return
    shutil.rmtree(path, onerror=_handle_remove_readonly)


def load_github_token(required: bool = True) -> Optional[str]:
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

    if required:
        raise RuntimeError(
            f"GitHub token not found. Set GITHUB_TOKEN in '{PARENT_ENV_PATH}' or in your environment."
        )
    return None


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
# LOCAL GIT CLONE CACHE CLIENT
# =============================================================================


class LocalRepoClient:
    """
    Reuses an existing local clone when present; otherwise clones the repository.

    With save=True the clone is kept under `.coupling_cache/repos/<owner>/<repo>`.
    With save=False the clone is created in a temporary directory and removed by
    `cleanup()` (the CLI calls it in a finally block).
    """

    def __init__(
        self,
        owner: str,
        repo: str,
        token: Optional[str] = None,
        cache_dir: Optional[Path] = None,
        save: bool = False,
    ) -> None:
        self.owner = owner
        self.repo = repo
        self.token = token
        self.save = save
        self.base_dir = Path(cache_dir) if cache_dir else DEFAULT_CACHE_DIR
        self.cache_path = self.base_dir / owner / repo
        self.repo_path: Optional[Path] = None
        self.reused_existing = False
        self._temp_root: Optional[Path] = None

    def _clone_url(self) -> str:
        return f"https://github.com/{self.owner}/{self.repo}.git"

    @staticmethod
    def _is_valid_repo(path: Path) -> bool:
        return (path / ".git").exists()

    def _run_git_clone(
        self, dest: Path, branch_ref: Optional[str], with_token: bool
    ) -> subprocess.CompletedProcess[str]:
        cmd: List[str] = ["git"]
        cmd += ["clone", "--depth", "1", "--no-tags"]
        if branch_ref:
            cmd += ["--branch", branch_ref, "--single-branch"]
        cmd += [self._clone_url(), str(dest)]

        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        # Ignore machine-wide credential helpers/headers: a stale Git Credential
        # Manager entry can otherwise turn a public clone into an auth failure.
        # Pass the PAT through the child environment, not Git's command line.
        git_config: List[Tuple[str, str]] = [
            ("credential.helper", ""),
            ("http.extraheader", ""),
            # Git for Windows otherwise fails checkout for paths beyond MAX_PATH.
            ("core.longpaths", "true"),
        ]
        if with_token and self.token:
            basic_token = base64.b64encode(
                f"x-access-token:{self.token}".encode("utf-8")
            ).decode("ascii")
            git_config.append(
                ("http.extraheader", f"Authorization: Basic {basic_token}")
            )
        env["GIT_CONFIG_COUNT"] = str(len(git_config))
        for index, (key, value) in enumerate(git_config):
            env[f"GIT_CONFIG_KEY_{index}"] = key
            env[f"GIT_CONFIG_VALUE_{index}"] = value
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            stdin=subprocess.DEVNULL,
        )

    def _clone(self, dest: Path, branch_ref: Optional[str]) -> None:
        proc = self._run_git_clone(dest, branch_ref, with_token=False)
        if proc.returncode != 0 and self.token:
            if dest.exists():
                _remove_tree(dest)
            proc = self._run_git_clone(dest, branch_ref, with_token=True)

        if proc.returncode != 0:
            if dest.exists():
                _remove_tree(dest)
            details = (proc.stderr or proc.stdout or "").strip()
            if not self.token:
                details += (
                    "\nHint: public repositories clone without a token; "
                    "private repositories require GITHUB_TOKEN."
                )
            else:
                details += (
                    "\nHint: verify that the GitHub token is valid and has access "
                    "to this repository. Public repositories are first cloned "
                    "without authentication."
                )
            raise RuntimeError(
                f"Failed to clone https://github.com/{self.owner}/{self.repo}: {details}"
            )

    def ensure_local_clone(self, branch_ref: Optional[str] = None) -> Path:
        if self._is_valid_repo(self.cache_path):
            self.repo_path = self.cache_path
            self.reused_existing = True
            return self.repo_path

        if self.cache_path.exists():
            raise RuntimeError(
                f"Cache path exists but is not a git repository: {self.cache_path}. "
                "Remove it or choose another cache directory."
            )

        if self.save:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            temp_root = Path(
                tempfile.mkdtemp(prefix=f".{self.repo}_", dir=self.cache_path.parent)
            )
            clone_dest = temp_root / "repo"
            try:
                self._clone(clone_dest, branch_ref)
                if self.cache_path.exists():
                    self.repo_path = self.cache_path
                    self.reused_existing = True
                else:
                    shutil.move(str(clone_dest), str(self.cache_path))
                    self.repo_path = self.cache_path
            finally:
                _remove_tree(temp_root)
            return self.repo_path

        temp_root = Path(tempfile.mkdtemp(prefix=f"coupling_{self.owner}_{self.repo}_"))
        clone_dest = temp_root / "repo"
        try:
            self._clone(clone_dest, branch_ref)
        except Exception:
            _remove_tree(temp_root)
            raise
        self._temp_root = temp_root
        self.repo_path = clone_dest
        return self.repo_path

    def cleanup(self) -> None:
        if self._temp_root is not None:
            _remove_tree(self._temp_root)
            self._temp_root = None

    def __enter__(self) -> "LocalRepoClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.cleanup()

    def list_repo_files(self) -> List[RepoFile]:
        if self.repo_path is None:
            raise RuntimeError("Repository clone has not been prepared yet.")

        files: List[RepoFile] = []
        root_path = self.repo_path
        for root, dirs, filenames in os.walk(root_path):
            dirs[:] = sorted(
                d
                for d in dirs
                if d not in IGNORED_DIRS and not os.path.islink(os.path.join(root, d))
            )
            for filename in sorted(filenames):
                full_path = Path(root) / filename
                if full_path.is_symlink():
                    continue
                try:
                    size = full_path.stat().st_size
                except OSError:
                    continue
                if size == 0 or size > 1_000_000:
                    continue
                rel_path = full_path.relative_to(root_path).as_posix()
                rf = RepoFile(path=rel_path, sha="", size=size)
                if not (rf.is_code or rf.is_config_or_iac):
                    continue
                try:
                    rf.content = full_path.read_bytes().decode("utf-8", errors="replace")
                except OSError as exc:
                    print(f"[WARN] Failed to read {rel_path}: {exc}", file=sys.stderr)
                    continue
                files.append(rf)
        return files
