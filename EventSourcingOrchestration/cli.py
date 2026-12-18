from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

try:
    from .models import FunctionUnit
    from .github_client import LocalRepoClient, load_github_token, normalize_provider, parse_github_url
    from .function_extractor import FunctionExtractor
    from .coupling_analyzer import ServerlessCouplingAnalyzer
except ImportError:
    from models import FunctionUnit
    from github_client import LocalRepoClient, load_github_token, normalize_provider, parse_github_url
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
        help="Output .csv file path (defaults to coupling_<owner>_<repo>_<provider>.csv)",
    )
    parser.add_argument(
        "-save",
        "--save",
        action="store_true",
        help="Keep the cloned repository in .coupling_cache/repos for future runs.",
    )
    parser.add_argument(
        "--include-isolated",
        action="store_true",
        help="Include findings isolated inside an Adapter / Anti-Corruption Layer.",
    )
    return parser.parse_args()


def write_findings_csv(output_path: Path, findings) -> Path:
    requested = Path(output_path).expanduser()
    try:
        requested.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise RuntimeError(
            f"Could not create output directory '{requested.parent}': {exc}"
        ) from exc

    suffix = requested.suffix or ".csv"
    stem = requested.stem if requested.suffix else requested.name
    candidates = [requested] + [
        requested.with_name(f"{stem}_{index}{suffix}") for index in range(1, 100)
    ]

    last_error: OSError | None = None
    for candidate in candidates:
        try:
            with candidate.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["file_path", "line", "roles", "keywords"],
                    delimiter=";",
                )
                writer.writeheader()
                for finding in findings:
                    writer.writerow(
                        {
                            "file_path": finding.file_path,
                            "line": finding.line,
                            "roles": "; ".join(finding.roles),
                            "keywords": "; ".join(finding.keywords),
                        }
                    )
            if candidate != requested:
                print(
                    f"[WARN] Could not write to '{requested}' ({last_error}). "
                    f"Wrote to '{candidate}' instead."
                )
            return candidate
        except PermissionError as exc:
            last_error = exc
            continue
        except OSError as exc:
            last_error = exc
            continue

    raise RuntimeError(
        f"Could not write CSV output to '{requested}' or fallback paths: {last_error}"
    )


def main() -> None:
    args = parse_args()
    repo_url = args.repo_url or input("Enter GitHub repository URL: ").strip()
    provider_raw = args.provider or input("Enter serverless provider (e.g., AWS, Azure): ").strip()

    token = load_github_token(required=False)
    provider = normalize_provider(provider_raw)
    owner, repo, branch_ref = parse_github_url(repo_url)

    client = LocalRepoClient(owner=owner, repo=repo, token=token, save=args.save)
    try:
        print(
            f"[1/6] Checking local repository cache for {owner}/{repo} "
            f"(Provider: {provider})..."
        )
        repo_path = client.ensure_local_clone(branch_ref)
        if client.reused_existing:
            print(f"      Reusing existing local clone: {repo_path}")
        elif args.save:
            print(f"      Cloned repository saved at: {repo_path}")
        else:
            print(f"      Cloned repository to temporary directory: {repo_path}")

        all_files = client.list_repo_files()
        print(f"[2/6] Indexed {len(all_files)} code/config files from local clone.")

        analyzer = ServerlessCouplingAnalyzer(
            owner=owner,
            repo=repo,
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

        findings = analyzer.build_findings(coupled_functions)
        output_path = (
            Path(args.output)
            if args.output
            else Path.cwd() / f"coupling_{owner}_{repo}_{provider}.csv"
        )
        written_path = write_findings_csv(output_path, findings)

        print(f"\nDone! Wrote {len(findings)} coupling finding(s) to: {written_path}")
    finally:
        client.cleanup()


if __name__ == "__main__":
    main()