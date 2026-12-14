# Event Sourcing and Proprietary Orchestration Coupling Detector

This project analyzes a GitHub repository without cloning it. Its goal is to identify code locations that are coupled to **event sourcing** or **proprietary orchestration**.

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
- A GitHub personal access token.
- Internet access for GitHub API requests.

The project uses packages including `requests` and `python-dotenv`. Optional `tree-sitter-languages` support improves extraction for additional languages.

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

### Optional command arguments

Choose the output file:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS --output results.txt
```

Include coupled units that are isolated in Adapter or ACL layers:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS --include-isolated
```

Combine both options as needed:

```powershell
python .\EventSourcingOrchestration\detect_coupling.py <repository-url> AWS --output results.txt --include-isolated
```

## Output

By default, the detector writes a text file named:

```text
coupling_<owner>_<repository>_<provider>.txt
```

Each line contains a GitHub permalink and its detected role:

```text
https://github.com/owner/repository/blob/<commit-sha>/path/to/file.py#L42 (Origin)
https://github.com/owner/repository/blob/<commit-sha>/path/to/file.py#L87 (Destination)
https://github.com/owner/repository/blob/<commit-sha>/path/to/file.yaml#L12 (Orchestrator)
```

A single line may contain several roles, for example:

```text
(Origin, Destination)
```

## Project structure

- `detect_coupling.py` — compatibility entrypoint and public imports.
- `cli.py` — command-line arguments and the complete analysis workflow.
- `github_client.py` — GitHub authentication, repository API access, commit resolution, and file downloading.
- `models.py` — `RepoFile`, `FunctionUnit`, and `IaCBinding` data structures.
- `constants.py` — provider-neutral extensions, exclusion lists, and detection regex patterns.
- `function_extractor.py` — AST and fallback extraction of functions and code units.
- `coupling_analyzer.py` — keyword filtering, role classification, channel linking, verification, mitigation checks, and output formatting.
- `ProviderKeywordsDict.py` — provider-specific keyword lists.
