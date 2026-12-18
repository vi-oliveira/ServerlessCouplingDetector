1. Replace GitHub API access with local cloning and a -save flag
Targets: EventSourcingOrchestration/github_client.py, cli.py
- Replace GitHubRepoClient API-based access with a LocalRepoClient.
- Use a canonical cache path: .coupling_cache/repos/<owner>/<repo>.
- Always check whether the repository already exists on disk at the cache path before cloning:
- If it exists and is a valid git repository, reuse it for the run without fetching or pulling.
- If it does not exist, clone it.
- Behavior of the new CLI flag:
- -save: clone into .coupling_cache/repos/<owner>/<repo> and keep it after execution.
- Without -save (default): clone into a temporary directory, run the analysis, then delete that temporary clone in a finally block so cleanup happens even on errors.
- If a repository already exists at the cache path, always reuse it and do not delete it, even when -save is not passed.
- Avoid partial clones:
- Clone into a temporary directory first.
- With -save, rename/move it into the canonical cache path only after clone succeeds.
- Without -save, use the temporary clone directly and remove it after analysis.
- Support repository URLs containing /tree/... via --branch on clone.
- Use the GitHub token only as a transient authentication header for private repositories; never store it in the git remote URL. Public repositories must work without a token.
- List files by walking the local working tree, skipping .git, IGNORED_DIRS, symlinks, empty files, and files above the existing size limit. Preserve existing extension filtering through RepoFile.
- Normalize paths to forward slashes.
- Since permalinks are removed, commit SHA resolution is no longer required for output. Remove commit_sha from the analysis/output path unless still needed for logging.
- Add .coupling_cache/ to .gitignore if not already ignored.
2. Track coupling line keywords
Targets: models.py, coupling_analyzer.py, constants.py
- Extend FunctionUnit with evidence storage, e.g. matched_keywords: Dict[str, Dict[int, Set[str]]] keyed by role and line number.
- Add a helper _record_match(unit, role, line_num, keywords) that updates:
- unit.roles
- unit.matched_lines[role]
- unit.matched_keywords[role][line_num]
- Populate keywords whenever a line is classified:
1. Provider keyword hits: run category-specific keyword matchers and record literal matched tokens.
2. Detector regex hits: extract the meaningful identifier from the matched API/construct (e.g. StartExecutionCommand, DynamoDBStreamEvent, ServiceBusTrigger, publish, PutCommand, StateMachine, S3EventSource). Fall back to a stable detector-family label when no identifier can be extracted.
- Apply this across all classification paths:
- IaC construct classification (_classify_iac_construct_unit)
- Signature/decorator and line scans (classify_function)
- IaC trigger bindings and orchestration definitions (extract_iac_and_orchestration_defs)
- Preserve evidence through channel extraction and link_and_verify_couplings.
- Deduplicate and sort keywords before output.
3. Export findings as CSV without permalinks
Targets: coupling_analyzer.py, cli.py
- Replace format_permalinks with a build_findings(coupled_functions) method returning structured findings with:
- file_path
- line
- roles
- keywords
- Keep existing isolation filtering: skip isolated units unless --include-isolated is passed.
- Merge roles/keywords for findings sharing the same (file_path, line).
- Sort deterministically by (file_path, line).
- Write CSV using Python's csv.writer, UTF-8, proper quoting, and header:
file_path,line,roles,keywords
- Join multiple roles and keywords with ;  inside quoted fields.
- No permalink column and no commit SHA needed in output.
- Default filename: coupling_<owner>_<repo>_<provider>.csv; update --output help text to .csv.
- Always write the header, even when there are no findings.
4. Update CLI workflow and documentation
Targets: cli.py, detect_coupling.py, EventSourcingOrchestration/ReadMe.md
- Add the -save flag to parse_args() (optionally also expose --save as an alias).
- Update progress messages from GitHub API fetching to local clone/cache status:
- [1/6] Checking local repository cache ...
- [2/6] Indexed N code/config files from local clone ...
- Read file contents directly from the clone; remove parallel blob fetching.
- Clean up temporary clone after analysis when -save is not used.
- Update detect_coupling.py exports/imports for the renamed client.
- Update the ReadMe:
- Repository cloning and cache reuse behavior.
- -save semantics and default temporary deletion.
- Requirement for git; optional token for public repositories.
- New CSV schema and updated examples.
- Remove permalink and commit SHA documentation.
5. Verification
- Run twice without -save: confirm the clone is deleted after each run.
- Run once with -save: confirm the clone remains at .coupling_cache/repos/<owner>/<repo>.
- Run again without -save after a saved clone exists: confirm the script detects and reuses the existing clone without cloning and without deleting it.
- Confirm no network clone occurs when a valid cached clone exists.
- Verify CSV output has columns file_path,line,roles,keywords, accurate file-relative paths/lines, non-empty keywords, and correct escaping when keywords contain commas/quotes.
- Smoke-test empty results and --include-isolated.