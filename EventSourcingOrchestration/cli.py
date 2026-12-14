from __future__ import annotations

import argparse
import re
from pathlib import Path

try:
    from .models import FunctionUnit
    from .github_client import GitHubRepoClient, load_github_token, normalize_provider, parse_github_url
    from .function_extractor import FunctionExtractor
    from .coupling_analyzer import ServerlessCouplingAnalyzer
except ImportError:
    from models import FunctionUnit
    from github_client import GitHubRepoClient, load_github_token, normalize_provider, parse_github_url
    from function_extractor import FunctionExtractor
    from coupling_analyzer import ServerlessCouplingAnalyzer

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Detect Event Sourcing and Proprietary Orchestration coupling in GitHub serverless repos."
    )
    parser.add_argument(
        "repo_url",
        nargs="?",
        help="GitHub repository URL (e.g., https://github.com/owner/repo)",
    )
    parser.add_argument(
        "provider",
        nargs="?",
        help="Target serverless provider (e.g., AWS, Azure, GCP, Cloudflare)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output .txt file path (defaults to coupling_<owner>_<repo>_<provider>.txt)",
    )
    parser.add_argument(
        "--include-isolated",
        action="store_true",
        help="Include findings isolated inside an Adapter / Anti-Corruption Layer.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    repo_url = args.repo_url or input("Enter GitHub repository URL: ").strip()
    provider_raw = args.provider or input("Enter serverless provider (e.g., AWS, Azure): ").strip()

    token = load_github_token()
    provider = normalize_provider(provider_raw)
    owner, repo, branch_ref = parse_github_url(repo_url)

    print(f"[1/6] Connecting to GitHub API for {owner}/{repo} (Provider: {provider})...")
    gh = GitHubRepoClient(token=token, owner=owner, repo=repo)
    commit_sha = gh.resolve_commit_sha(branch_ref)
    print(f"      Resolved commit SHA: {commit_sha}")

    all_files = gh.list_repo_files(commit_sha)
    print(f"[2/6] Indexed {len(all_files)} code/config files. Fetching contents...")
    gh.fetch_files_parallel(all_files)

    analyzer = ServerlessCouplingAnalyzer(
        owner=owner,
        repo=repo,
        commit_sha=commit_sha,
        provider=provider,
        include_isolated=args.include_isolated,
    )

    # Step 1: Keyword-based candidate filtering
    candidate_files = analyzer.filter_candidate_files(all_files)
    print(f"[3/6] Step 1 matched {len(candidate_files)} provider-relevant files.")

    # Step 2: AST extraction with regex fallbacks + IaC/Orchestration definitions
    iac_bindings, iac_orch_units = analyzer.extract_iac_and_orchestration_defs(candidate_files)
    file_by_path = {rf.path: rf for rf in candidate_files}

    # Verify that the repository explicitly configures a DB Change Stream + stream consumer
    repo_has_stream_config = any(
        re.search(
            r"\b(?:StreamViewType|StreamSpecification|CosmosDBTrigger|"
            r"onDocumentCreated|onDocumentUpdated|onDocumentDeleted)\b",
            rf.content,
        )
        for rf in candidate_files
    )
    repo_has_stream_consumer = any(
        re.search(
            r"\b(?:DynamoEventSource|DynamoDBStreamEvent|CosmosDBTrigger|"
            r"onDocumentCreated|onDocumentUpdated|onDocumentDeleted)\b",
            rf.content,
        )
        for rf in candidate_files
    )
    repo_has_db_stream = repo_has_stream_config and repo_has_stream_consumer
    # Table-level check: which tables actually have a change stream enabled?
    analyzer.stream_table_groups = analyzer.collect_stream_enabled_tables(candidate_files)
    analyzer.injected_table_token_sets = analyzer.collect_injected_table_tokens(all_files)

    extracted_functions: List[FunctionUnit] = list(iac_orch_units)
    for rf in candidate_files:
        if rf.is_code:
            extracted_functions.extend(FunctionExtractor.extract(rf))
    print(f"[4/6] Step 2 extracted {len(extracted_functions)} functions/definitions.")

    # Steps 3–19: Classify roles and verify Origin/Destination/Orchestrator links
    for fn in extracted_functions:
        if fn.kind != "orchestration_definition":
            rf = file_by_path.get(fn.file_path)
            is_iac = analyzer._is_iac_code_file(rf) if rf else False
            content = rf.content if rf else ""
            analyzer.classify_function(
                fn,
                iac_bindings,
                is_iac_file=is_iac,
                file_content=content,
                repo_has_db_stream=repo_has_db_stream,
            )
        analyzer.extract_channels_and_targets(fn, iac_bindings)

    coupled_functions = analyzer.link_and_verify_couplings(extracted_functions, iac_bindings)
    print(f"[5/6] Steps 3–19 identified {len(coupled_functions)} coupled units.")

    # Steps 20–21: Adapter / Anti-Corruption Layer mitigation check
    analyzer.evaluate_mitigation_isolation(coupled_functions, all_files)
    isolated_count = sum(1 for f in coupled_functions if f.is_isolated)
    print(f"[6/6] Steps 20–21 marked {isolated_count} units as isolated in Adapter/ACL layers.")

    output_lines = analyzer.format_permalinks(coupled_functions)
    output_path = (
        Path(args.output)
        if args.output
        else Path.cwd() / f"coupling_{owner}_{repo}_{provider}.txt"
    )
    output_path.write_text("\n".join(output_lines) + ("\n" if output_lines else ""), encoding="utf-8")

    print(f"\nDone! Wrote {len(output_lines)} coupling permalink(s) to: {output_path}")


if __name__ == "__main__":
    main()