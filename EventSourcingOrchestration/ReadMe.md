# Event Sourcing and Proprietary Orchestration Coupling Detector

This project analyzes a GitHub repository by cloning it locally and reusing an existing clone when available. Its goal is to identify code locations that are coupled to **event sourcing** or **proprietary orchestration**.

Proprietary triggers include notification topics, storage triggers, and proprietary orchestration flows such as AWS Step Functions and Azure Durable Functions.

The detector finds:

- **Origin** functions that publish or emit events.
- **Destination** functions that receive or process events.
- **Orchestrator** functions that invoke workflows or orchestration activities.
- **Mitigation** cases where provider-specific code is isolated in an adapter, anti-corruption layer, or ports-and-adapters structure.

Functions may have more than one role, such as Origin and Destination.

## How the algorithm works

1. The repository is searched for provider-specific keywords related to event sources, event types, triggers, messaging, and orchestration mechanisms using `ProviderKeywordsDict.py`.

2. Candidate code and configuration files are filtered. Tests and browser-side frontend files may be excluded from the analysis.

3. Each candidate code file is parsed using an appropriate AST or parser. `FunctionExtractor` extracts functions, methods, lambdas, decorators, and other units of code.

4. Language-specific regular expressions are used as fallbacks when parsing fails.

5. **Origin detection:** functions containing event publishing or emitting calls, such as `publish`, `sendMessage`, `putEvents`, `send`, or `emit`, are classified as potential event origins.

6. **Destination detection:** functions that receive event objects as parameters, use event handler signatures, or contain event-processing methods are classified as potential event destinations.

7. **Orchestrator detection:** functions containing calls such as `StartExecution`, `StartNewAsync`, `callActivity`, or `callSubOrchestrator`, or referencing orchestration definitions, are classified as potential orchestrators.

8. A function may receive several roles at once.

9. For each **Origin**, the detector searches for potential destination functions using shared channels, subscriptions, infrastructure bindings, or explicit invocations.

10. It identifies the event source, topic, queue, stream, or event bus used by the origin.

11. It searches for functions configured to receive events from that source.

12. It searches for destination functions subscribed to the same topic, queue, stream, or event bus.

13. It searches for explicit references or invocations of another function.

14. For each **Destination**, the detector searches for potential origin functions using the source or channel from which events arrive.

15. It identifies the event source, topic, queue, stream, or event bus received by the destination.

16. It searches for functions that publish, emit, or send events to that source.

17. It searches for functions that explicitly invoke the destination.

18. For each **Orchestrator**, the detector identifies the activities and functions involved in the execution flow.

19. It searches orchestration definitions for references to function names, activity names, or function identifiers.

20. For each coupled function, the detector checks whether provider-specific code is isolated from business logic.

21. A function is considered isolated when it is in an adapter, ACL, ports, gateway, infrastructure, or similar mitigation layer and business-logic modules do not import its provider types.

## Requirements

- Python 3.10 or newer is recommended.
- `git` available on `PATH`.
- Internet access for the initial clone of a repository.
- A GitHub personal access token is optional for public repositories and required for private repositories.

The project uses packages including `python-dotenv`. Optional `tree-sitter-languages` support improves extraction for additional languages.

Set the token through one of these environment variable names:

- `GITHUB_TOKEN`
- `GH_TOKEN`
- `GITHUB_PAT`

The detector also looks for the token in `CouplingDetector/.env`. Create the `.env` file as:

```text
GITHUB_TOKEN=your_github_token
```

## How to run

Open a terminal at the `CouplingDetector` folder and run:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <github-repository-url> <provider>
```

You can omit the arguments and enter them interactively:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py
```

Supported provider names are defined in `ProviderKeywordsDict.py`, including names such as:

- `AWS`
- `AZURE`
- `GCP`
- `IBM_CLOUD`
- `ORACLE_CLOUD`
- `ALIBABA_CLOUD`
- `TENCENT_CLOUD`
- `HUAWEI_CLOUD`
- `CLOUDFLARE`
- `DIGITALOCEAN`

Aliases such as `Amazon`, `Google Cloud`, and `Microsoft Azure` may also be accepted.

### Cloning and local cache behavior

- Before cloning, the script always checks whether the repository is already present at `.coupling_cache/repos/<owner>/<repo>`.
- If present, that local clone is reused without fetching or cloning again.
- By default, a newly cloned repository is placed in a temporary directory and deleted after analysis.
- Use `-save` to keep the newly cloned repository in `.coupling_cache/repos/<owner>/<repo>` for future runs.
- Repositories already saved in the cache are never deleted by a later run without `-save`.

### Optional command arguments

Keep the cloned repository locally:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS -save
```

Choose the output file:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS --output results.csv
```

Include coupled units that are isolated in Adapter or ACL layers:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS --include-isolated
```

Combine options as needed:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS -save --output results.csv --include-isolated
```

## Output

By default, the detector writes a CSV file named:

```text
coupling_<owner>_<repository>_<provider>.csv
```

The CSV has the following columns:

- `file_path` — repository-relative path of the analyzed file.
- `line` — line number considered coupled.
- `roles` — detected roles (`Origin`, `Destination`, `Orchestrator`), separated by `; `.
- `keywords` — provider keywords or API identifiers that caused the classification, separated by `; `.

Example:

```csv
file_path,line,roles,keywords
src/handlers/order.py,42,Origin,PutCommand; dynamoStream; StreamViewType
src/handlers/shipment.py,87,Destination,SNSEvent; @sns_lambda
workflows/order.yaml,12,Orchestrator,StartAt; StateMachine; Task
```

A single line may contain several roles, for example:

```text
Origin; Destination
```

## Project structure

- `detect_coupling.py` — compatibility entrypoint and public imports.
- `cli.py` — command-line arguments and the complete analysis workflow.
- `github_client.py` — GitHub URL parsing, local clone cache management, cloning, and file reading.
- `models.py` — `RepoFile`, `FunctionUnit`, `IaCBinding`, and `CouplingFinding` data structures.
- `constants.py` — provider-neutral extensions, exclusion lists, and detection regex patterns.
- `function_extractor.py` — AST and fallback extraction of functions and code units.
- `coupling_analyzer.py` — keyword filtering, role classification, channel linking, verification, mitigation checks, and finding generation.
- `ProviderKeywordsDict.py` — provider-specific keyword lists.
