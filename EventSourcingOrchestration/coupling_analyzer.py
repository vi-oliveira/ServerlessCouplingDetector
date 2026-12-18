from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

try:
    from .ProviderKeywordsDict import PROVIDER_KEYWORDS
    from .constants import *
    from .models import RepoFile, FunctionUnit, IaCBinding, CouplingFinding
except ImportError:
    from ProviderKeywordsDict import PROVIDER_KEYWORDS
    from constants import *
    from models import RepoFile, FunctionUnit, IaCBinding, CouplingFinding

class ServerlessCouplingAnalyzer:
    def __init__(
        self,
        owner: str,
        repo: str,
        provider: str,
        include_isolated: bool = False,
        commit_sha: str = "",
    ) -> None:
        self.owner = owner
        self.repo = repo
        self.commit_sha = commit_sha
        self.provider = provider
        self.include_isolated = include_isolated
        self.kw = PROVIDER_KEYWORDS[provider]
        # Token groups, one per stream-enabled table declared in the repo (see Step 5B)
        self.stream_table_groups: List[Set[str]] = []
        # Table tokens injected into DAO/repository classes (super(...) / new XDao(...))
        self.injected_table_token_sets: List[Set[str]] = []

        # Build sanitized keyword matchers (filtering generic words from PROVIDER_KEYWORDS)
        self.step1_terms: Set[str] = self._collect_terms(
            [
                "event_sources",
                "event_types",
                "event_triggers",
                "orchestration",
                "orchestration_terms",
                "messaging",
                "faas",
                "sdk",
                "configuration",
                "api_terms",
            ]
        )
        self.strong_provider_terms: Set[str] = self._collect_terms(
            [
                "event_types",
                "event_triggers",
                "messaging",
                "orchestration",
                "orchestration_terms",
                "sdk",
            ]
        )
        self.origin_kw_re = self._compile_keyword_regex(
            self.kw.get("messaging", []) + self.kw.get("event_sources", [])
        )
        self.dest_kw_re = self._compile_keyword_regex(
            self.kw.get("event_types", []) + self.kw.get("event_triggers", [])
        )
        self.orch_kw_re = self._compile_keyword_regex(
            self.kw.get("orchestration", []) + self.kw.get("orchestration_terms", [])
        )
        self.step1_re = self._compile_keyword_regex(list(self.step1_terms))
        self.strong_provider_re = self._compile_keyword_regex(list(self.strong_provider_terms))
        self.evidence_category_res: Dict[str, re.Pattern[str]] = {
            cat: self._compile_keyword_regex(self.kw.get(cat, []))
            for cat in (
                "event_sources",
                "event_types",
                "event_triggers",
                "messaging",
                "orchestration",
                "orchestration_terms",
                "sdk",
                "configuration",
            )
        }

    def _collect_terms(self, categories: Iterable[str]) -> Set[str]:
        terms: Set[str] = set()
        for cat in categories:
            for item in self.kw.get(cat, []):
                cleaned = item.strip()
                if len(cleaned) < 3:
                    continue
                if cleaned.lower() in GENERIC_STOPWORDS:
                    continue
                terms.add(cleaned)
        return terms

    @staticmethod
    def _compile_keyword_regex(terms: Iterable[str]) -> re.Pattern[str]:
        escaped = sorted(
            {
                re.escape(t.strip())
                for t in terms
                if len(t.strip()) >= 3 and t.strip().lower() not in GENERIC_STOPWORDS
            },
            key=len,
            reverse=True,
        )
        if not escaped:
            return re.compile(r"(?!x)x")
        return re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(escaped) + r")(?![A-Za-z0-9_])")

    @staticmethod
    def _extract_identifiers(text: str) -> Set[str]:
        tokens: Set[str] = set()
        for ident in re.findall(
            r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*", text
        ):
            if ident.lower() in EVIDENCE_TOKEN_NOISE:
                continue
            root = ident.split(".")[0].lower()
            if root in EVIDENCE_TOKEN_NOISE:
                continue
            tokens.add(ident)
        return tokens

    def _collect_line_keywords(
        self,
        line: str,
        role: str = "",
        patterns: Iterable[re.Pattern[str]] = (),
    ) -> Set[str]:
        keywords: Set[str] = set()
        if role:
            for category in ROLE_EVIDENCE_CATEGORIES.get(role, ()):
                rx = self.evidence_category_res.get(category)
                if rx is not None:
                    for match in rx.finditer(line):
                        keywords.add(match.group(0))
        for pattern in patterns:
            for match in pattern.finditer(line):
                keywords.update(self._extract_identifiers(match.group(0)))
        return keywords

    def _record_match(
        self,
        unit: FunctionUnit,
        role: str,
        line_num: int,
        keywords: Optional[Iterable[str]] = None,
    ) -> None:
        unit.roles.add(role)
        unit.matched_lines.setdefault(role, set()).add(line_num)
        kw_set = {k for k in (keywords or ()) if k}
        if not kw_set:
            kw_set = {f"{role.lower()}_pattern"}
        role_keywords = unit.matched_keywords.setdefault(role, {})
        role_keywords.setdefault(line_num, set()).update(kw_set)

    @staticmethod
    def _strip_line_comment(line: str, language: str) -> str:
        """Strips trailing single-line comments while preserving decorators/strings."""
        stripped = line.strip()
        if language in {"python", "ruby", "iac"}:
            if stripped.startswith("#"):
                return ""
            return re.sub(r"\s+#.*$", "", line)
        if stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
            return ""
        return re.sub(r"(?<!:)//.*$", "", line)

    # -------------------------------------------------------------------------
    # DOMAIN EXCLUSION / CONTEXT CLASSIFICATION HELPERS
    # -------------------------------------------------------------------------
    @staticmethod
    def _is_test_file(repo_file: RepoFile) -> bool:
        """Excludes unit, integration, and e2e test suites / fixtures."""
        path_obj = Path(repo_file.path)
        parts = {p.lower() for p in path_obj.parts[:-1]}
        if parts & TEST_PATH_SEGMENTS:
            return True
        lower_name = path_obj.name.lower()
        return any(
            lower_name.endswith(suffix)
            for suffix in (
                ".test.ts",
                ".test.js",
                ".spec.ts",
                ".spec.js",
                "_test.py",
                "_test.go",
                "test.java",
                "tests.cs",
            )
        )

    @staticmethod
    def _is_frontend_ui_file(repo_file: RepoFile) -> bool:
        """Excludes browser-side UI components/hooks (e.g. React hooks, flash messages)."""
        parts = {p.lower() for p in Path(repo_file.path).parts[:-1]}
        if repo_file.extension in {".tsx", ".jsx"}:
            return True
        if (parts & FRONTEND_PATH_SEGMENTS) and FRONTEND_IMPORT_RE.search(repo_file.content):
            return True
        if FRONTEND_IMPORT_RE.search(repo_file.content) and not re.search(
            r"\b(?:aws-sdk|@aws-sdk|boto3|@azure/|@google-cloud/|aws-lambda)\b",
            repo_file.content,
        ):
            return True
        return False

    @staticmethod
    def _is_iac_code_file(repo_file: RepoFile) -> bool:
        """Identifies IaC-in-code files (AWS CDK, Pulumi, CDKTF constructs/stacks)."""
        lower_name = Path(repo_file.path).name.lower()
        if any(
            lower_name.endswith(suffix)
            for suffix in (
                "-construct.ts",
                "-construct.js",
                "-stack.ts",
                "-stack.js",
                "_construct.py",
                "_stack.py",
            )
        ):
            return True
        return bool(IAC_CODE_IMPORT_RE.search(repo_file.content))

    @staticmethod
    def _is_cfn_custom_resource_unit(unit: FunctionUnit, file_content: str) -> bool:
        """Detects CloudFormation Custom Resource lifecycle handlers (Create/Update/Delete)."""
        combined = f"{file_content}\n{unit.body}"
        if CFN_CUSTOM_RESOURCE_RE.search(combined):
            return True
        if (
            re.search(r"\bRequestType\b", unit.body)
            and re.search(r"\b(?:ResponseURL|PhysicalResourceId)\b", unit.body)
        ):
            return True
        return False

    @staticmethod
    def _is_cdn_edge_http_middleware(unit: FunctionUnit) -> bool:
        """
        Detects CloudFront Functions / Lambda@Edge HTTP viewer/origin middleware
        that manipulates synchronous HTTP headers/URIs rather than event streams.
        """
        has_http_edge_event = bool(
            re.search(
                r"\b(?:CloudFrontRequestEvent|CloudFrontResponseEvent|"
                r"event\.request\.(?:headers|uri|querystring|cookies|method)|"
                r"event\.response\.(?:headers|status|statusDescription|cookies))\b",
                unit.body,
            )
        )
        if not has_http_edge_event:
            return False
        has_event_broker_payload = bool(
            re.search(
                r"\b(?:Records|detail-type|S3Event|SQSEvent|SNSEvent|KinesisStreamEvent|"
                r"DynamoDBStreamEvent|EventBridgeEvent)\b",
                unit.body,
            )
        )
        return not has_event_broker_payload

    @staticmethod
    def _is_cache_dao_context(file_path: str, file_content: str) -> bool:
        """Identifies ephemeral cache DAOs/tables whose writes do not trigger event streams."""
        path_tokens = set(re.split(r"[/\\._-]+", file_path.lower()))
        if "cache" in path_tokens:
            return True
        if re.search(
            r"\bclass\s+\w*Cache\w*\b|\bCACHE_TABLE\b|\bcacheTable\b",
            file_content,
            re.IGNORECASE,
        ):
            return True
        return False

    @staticmethod
    def _is_non_event_sourced_db_write(
        unit: FunctionUnit, lines: List[str], offset: int, file_content: str
    ) -> bool:
        """
        Distinguishes standard data-modifying CRUD or auxiliary single-table control
        records from primary stream-backed entity persistence:
        1. Sentinel / control / uniqueness lock items (e.g. DEFAULT / DEFAULT_POLICY records).
        2. DAO subclasses (extends BaseDAO / BaseDao) or methods delegating primary entity
           CRUD to super.* while issuing direct low-level PutCommand/DeleteCommand calls
           for auxiliary control records.
        """
        start = max(0, offset - 8)
        end = min(len(lines), offset + 10)
        local_window = "\n".join(lines[start:end])

        # Check local window and enclosing method body for sentinel/control-record identifiers
        if DB_CONTROL_RECORD_CONTEXT_RE.search(local_window) or DB_CONTROL_RECORD_CONTEXT_RE.search(
            unit.body
        ):
            return True

        # Check if file defines control/sentinel constants referenced inside the method
        for const_match in re.finditer(
            r"\b([A-Z][A-Z0-9_]*(?:DEFAULT|CONTROL|LOCK|SENTINEL|SINGLETON)[A-Z0-9_]*)\b",
            file_content,
        ):
            const_name = const_match.group(1)
            if re.search(rf"\b{re.escape(const_name)}\b", unit.body):
                return True

        # Subclasses extending BaseDAO / BaseDao delegate primary entity CRUD to super.*;
        # direct low-level docClient.send(new PutCommand/DeleteCommand) calls in the subclass
        # are auxiliary/control writes rather than primary entity persistence
        if re.search(r"\bextends\s+BaseDao\b", file_content, re.IGNORECASE):
            return True

        if re.search(r"\bsuper\.(?:create|update|delete|save|put|remove)\s*\(", unit.body):
            return True

        return False

    # -------------------------------------------------------------------------
    # TABLE-LEVEL STREAM VERIFICATION (Step 5B)
    # -------------------------------------------------------------------------
    @staticmethod
    def _identifier_tokens(expr: str) -> Set[str]:
        """Splits camelCase / snake_case / SCREAMING_CASE into informative lowercase tokens."""
        spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", expr)
        parts = re.split(r"[^A-Za-z0-9]+", spaced)
        return {
            p.lower() for p in parts if len(p) >= 3 and p.lower() not in TABLE_GENERIC_TOKENS
        }

    @staticmethod
    def _balanced_block(text: str, open_idx: int, limit: int = 4000) -> str:
        """Returns text from the bracket at open_idx up to its matching closing bracket."""
        depth = 0
        for i in range(open_idx, min(len(text), open_idx + limit)):
            ch = text[i]
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
                if depth <= 0:
                    return text[open_idx : i + 1]
        return text[open_idx : open_idx + limit]

    def collect_stream_enabled_tables(self, files: List[RepoFile]) -> List[Set[str]]:
        """
        Finds DynamoDB tables that really have a change stream enabled (CDK/Pulumi
        constructs, CloudFormation/SAM, Terraform) and returns one identifying token
        group per table (construct id, variable name, tableName literal, and the
        environment variables that expose that table to Lambda code).
        """
        groups: List[Set[str]] = []
        env_aliases: List[Tuple[Set[str], Set[str]]] = []

        for rf in files:
            if self._is_test_file(rf):
                continue
            content = rf.content

            for line in content.splitlines():
                m = ENV_ALIAS_RE.search(line)
                if m and re.search(r"tableName|tableArn|table_name|table_arn|Ref\b|\.ref\b", m.group(2)):
                    name_tokens = self._identifier_tokens(m.group(1))
                    rhs_tokens = self._identifier_tokens(m.group(2))
                    if name_tokens and rhs_tokens:
                        env_aliases.append((name_tokens, rhs_tokens))

            if rf.is_code:
                for m in IAC_TABLE_CONSTRUCT_RE.finditer(content):
                    block = self._balanced_block(content, m.end() - 1)
                    if not STREAM_IN_BLOCK_RE.search(block):
                        continue
                    if "dynamodb" not in content.lower() and "partitionKey" not in block:
                        continue
                    tokens: Set[str] = set()
                    line_start = content.rfind("\n", 0, m.start()) + 1
                    var_m = re.search(
                        r"(\w+)\s*(?::\s*[\w.<>]+)?\s*=\s*$", content[line_start : m.start()]
                    )
                    if var_m:
                        tokens |= self._identifier_tokens(var_m.group(1))
                    first_str = re.search(r"['\"]([^'\"]+)['\"]", block)
                    if first_str:
                        tokens |= self._identifier_tokens(first_str.group(1))
                    for tn in TABLE_NAME_EXPR_RE.finditer(block):
                        if tn.group(1):
                            tokens |= self._identifier_tokens(tn.group(1))
                    if tokens:
                        groups.append(tokens)

            elif rf.is_config_or_iac:
                lines = content.splitlines()
                for i, line in enumerate(lines):
                    if not CONFIG_STREAM_RE.search(line):
                        continue
                    for j in range(i, max(-1, i - 60), -1):
                        if not CONFIG_TABLE_DECL_RE.search(lines[j]):
                            continue
                        tokens = set()
                        tf_name = re.search(r'aws_dynamodb_table"\s+"(\w+)"', lines[j])
                        if tf_name:
                            tokens |= self._identifier_tokens(tf_name.group(1))
                        for k in range(j, max(-1, j - 4), -1):
                            key = re.match(r'^\s*"?([A-Za-z0-9_]+)"?\s*:\s*\{?\s*$', lines[k])
                            if key and k != j:
                                tokens |= self._identifier_tokens(key.group(1))
                                break
                        for k in range(j, min(len(lines), j + 60)):
                            for tn in TABLE_NAME_EXPR_RE.finditer(lines[k]):
                                if tn.group(1):
                                    tokens |= self._identifier_tokens(tn.group(1))
                        if tokens:
                            groups.append(tokens)
                        break

        # Extend each stream table with the env-var names that expose it to the code
        for group in groups:
            for name_tokens, rhs_tokens in env_aliases:
                if rhs_tokens & group:
                    group |= name_tokens
        return groups

    def collect_injected_table_tokens(self, files: List[RepoFile]) -> List[Set[str]]:
        """
        Generic repositories (e.g. BaseDao) receive the table name through the constructor.
        Collect the table identifiers that subclasses / callers pass in, so a write through
        `this.tableName` can be matched against the stream-enabled tables.
        """
        call_re = re.compile(
            r"\bsuper\s*\(([^)]*)\)|"
            r"\bnew\s+\w*(?:Dao|DAO|Repository|Repo|Store)\w*\s*(?:<[^>]*>)?\s*\(([^)]*)\)"
        )
        result: List[Set[str]] = []
        for rf in files:
            if not rf.is_code or self._is_test_file(rf):
                continue
            for m in call_re.finditer(rf.content):
                args = m.group(1) if m.group(1) is not None else m.group(2)
                for arg in (args or "").split(","):
                    if re.search(r"table|process\.env|environ", arg, re.IGNORECASE):
                        tokens = self._identifier_tokens(arg)
                        if tokens:
                            result.append(tokens)
        return result

    @staticmethod
    def _is_generic_repository_file(file_content: str) -> bool:
        """A base/generic DAO: does not itself extend another DAO/repository class."""
        return not re.search(r"\bextends\s+\w*(?:Dao|DAO|Repository)\b", file_content)

    def _resolve_write_table_token_sets(
        self, lines: List[str], offset: int, unit: FunctionUnit, file_content: str
    ) -> Tuple[List[Set[str]], bool]:
        """Best-effort resolution of the written table (identifier tokens, is_parametric)."""
        raw_line = lines[offset]
        exprs: List[str] = []

        for p in DB_STREAM_MUTATION_PATTERNS:
            pm = p.search(raw_line)
            if not pm:
                continue
            text = "\n".join(lines[offset:])
            block = self._balanced_block(text, pm.end() - 1)
            for tn in TABLE_NAME_EXPR_RE.finditer(block):
                exprs.append(tn.group(1) or "TableName")
            break

        if not exprs:  # command built in a variable beforehand: look at the whole method
            for tn in TABLE_NAME_EXPR_RE.finditer(unit.body):
                exprs.append(tn.group(1) or "TableName")
            for tm in PY_TABLE_RESOURCE_RE.finditer(unit.body):
                exprs.append(tm.group(1))
            for tm in PY_TABLE_RESOURCE_RE.finditer(file_content):
                exprs.append(tm.group(1))

        token_sets: List[Set[str]] = []
        parametric = False
        for expr in exprs:
            tokens = self._identifier_tokens(expr)
            if not tokens:
                # generic identifier such as `this.tableName`: resolve its assignment in the file
                idents = re.findall(r"[A-Za-z_]\w*", expr)
                ident = idents[-1] if idents else ""
                if ident:
                    for am in re.finditer(
                        rf"(?:this\.|self\.)?\b{re.escape(ident)}\b\s*(?::[^=\n]+)?=\s*([^;\n]+)",
                        file_content,
                    ):
                        tokens |= self._identifier_tokens(am.group(1))
                    for sm in re.finditer(r"\bsuper\s*\(([^)]*)\)", file_content):
                        tokens |= self._identifier_tokens(sm.group(1))
            if tokens:
                token_sets.append(tokens)
            else:
                parametric = True  # table name injected at runtime (e.g. this.tableName)
        return token_sets, parametric

    def _write_targets_stream_table(
        self, lines: List[str], offset: int, unit: FunctionUnit, file_content: str
    ) -> bool:
        """
        True only when the written table can be resolved AND matches a table that has
        a change stream enabled. Unresolvable targets are NOT assumed to emit events.
        """
        token_sets, parametric = self._resolve_write_table_token_sets(
            lines, offset, unit, file_content
        )
        # 1. Table resolved: it must be a stream-enabled table.
        for write_tokens in token_sets:
            if any(write_tokens <= group for group in self.stream_table_groups):
                return True
        # 2. Table injected into a generic repository (e.g. BaseDao writing to this.tableName):
        #    it persists entities for whichever table subclasses pass in, so it is stream-backed
        #    unless the injected tables are known and none of them has a stream.
        if parametric and self._is_generic_repository_file(file_content):
            if not self.stream_table_groups or not self.injected_table_token_sets:
                return True
            return any(
                inj & group
                for inj in self.injected_table_token_sets
                for group in self.stream_table_groups
            )
        return False

    # -------------------------------------------------------------------------
    # STEP 1: Filter repository files containing provider-specific keywords
    # -------------------------------------------------------------------------
    def filter_candidate_files(self, all_files: List[RepoFile]) -> List[RepoFile]:
        config_names = {c.lower() for c in self.kw.get("configuration", []) if "." in c}
        candidates: List[RepoFile] = []
        for rf in all_files:
            if self._is_test_file(rf):
                continue
            if rf.is_code and self._is_frontend_ui_file(rf):
                continue
            fname = Path(rf.path).name.lower()
            if (
                fname in config_names
                or self.step1_re.search(rf.content)
                or self.strong_provider_re.search(rf.content)
            ):
                candidates.append(rf)
        return candidates

    # -------------------------------------------------------------------------
    # IaC & Orchestration Definition Parsing (supports Steps 10–19)
    # -------------------------------------------------------------------------
    def extract_iac_and_orchestration_defs(
        self, candidate_files: List[RepoFile]
    ) -> Tuple[List[IaCBinding], List[FunctionUnit]]:
        bindings: List[IaCBinding] = []
        orch_units: List[FunctionUnit] = []

        handler_re = re.compile(
            r"(?:handler|entry_point|entrypoint|functionName|FunctionName|scriptFile)\s*[:=]\s*['\"]?([A-Za-z0-9_./:-]+)",
            re.IGNORECASE,
        )
        channel_re = re.compile(
            r"(?:topic|queue|stream|bucket|table|eventBus|event_bus|bus|arn|TopicArn|QueueUrl|"
            r"StreamName|EventBusName|StateMachineArn|queue_name|topic_name)\s*[:=]\s*['\"]?([A-Za-z0-9_.:/${}-]+)",
            re.IGNORECASE,
        )
        asl_task_re = re.compile(
            r'"(?:Resource|FunctionName|StateMachineArn|ActivityArn)"\s*:\s*"([^"]+)"'
        )

        for rf in candidate_files:
            if not rf.is_config_or_iac:
                continue
            lines = rf.content.splitlines()
            current_handler = ""
            orch_matched_lines: Set[int] = set()
            orch_matched_keywords: Dict[int, Set[str]] = {}
            orch_targets: Set[str] = set()

            for idx, line in enumerate(lines, start=1):
                h_match = handler_re.search(line)
                if h_match:
                    current_handler = h_match.group(1).split(".")[-1].split("/")[-1]

                c_match = channel_re.search(line)
                if c_match:
                    channel_val = c_match.group(1)
                    bindings.append(
                        IaCBinding(
                            file_path=rf.path,
                            line=idx,
                            binding_type="trigger",
                            channel_name=channel_val,
                            target_handler=current_handler,
                            raw_snippet=line.strip(),
                        )
                    )

                if self.orch_kw_re.search(line) or any(
                    p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS
                ):
                    orch_matched_lines.add(idx)
                    line_keywords = self._collect_line_keywords(
                        line,
                        "Orchestrator",
                        list(ORCHESTRATOR_CALL_PATTERNS)
                        + list(IAC_ORCHESTRATOR_CONSTRUCT_PATTERNS),
                    )
                    if not line_keywords:
                        line_keywords = {"orchestrator_pattern"}
                    orch_matched_keywords[idx] = line_keywords
                    for t_match in asl_task_re.finditer(line):
                        target_id = t_match.group(1).split(":")[-1].split("/")[-1]
                        orch_targets.add(target_id)

            if orch_matched_lines and any(
                k in rf.content
                for k in (
                    "StartAt",
                    "AWS::StepFunctions::StateMachine",
                    "AWS::Serverless::StateMachine",
                    "Microsoft.Logic/workflows",
                    "google_workflows_workflow",
                    "aliyun_serverless_workflow_flow",
                    "WorkflowDefinition",
                )
            ):
                first_line = min(orch_matched_lines)
                unit = FunctionUnit(
                    file_path=rf.path,
                    language="iac",
                    name=Path(rf.path).stem,
                    kind="orchestration_definition",
                    start_line=first_line,
                    end_line=len(lines),
                    params="",
                    decorators=[],
                    body=rf.content,
                    roles={"Orchestrator"},
                    matched_lines={
                        "Origin": set(),
                        "Destination": set(),
                        "Orchestrator": orch_matched_lines,
                    },
                    matched_keywords={
                        "Origin": {},
                        "Destination": {},
                        "Orchestrator": orch_matched_keywords,
                    },
                    orchestrated_targets=orch_targets,
                    has_provider_evidence=True,
                    has_strong_coupling_api=True,
                )
                orch_units.append(unit)

        return bindings, orch_units

    # -------------------------------------------------------------------------
    # STEPS 3–8: Classify Functions as Origin, Destination, and/or Orchestrator
    # -------------------------------------------------------------------------
    def _classify_iac_construct_unit(
        self, unit: FunctionUnit, iac_bindings: List[IaCBinding]
    ) -> None:
        """
        Evaluates IaC-in-code constructs (AWS CDK / Pulumi) strictly for event-trigger
        bindings and state-machine/orchestration definitions, ignoring IAM policies,
        Lambda environment variables, and CloudFront distribution configurations.
        """
        lines = unit.body.splitlines()
        in_env_block = False
        env_brace_depth = 0

        for offset, raw_line in enumerate(lines):
            abs_line = unit.start_line + offset
            line = self._strip_line_comment(raw_line, unit.language)
            if not line.strip():
                continue

            # Track `environment: { ... }` blocks so Lambda env vars are never flagged
            if re.search(r"\benvironment\s*:\s*\{", line):
                in_env_block = True
                env_brace_depth = line.count("{") - line.count("}")
                if env_brace_depth <= 0:
                    in_env_block = False
                continue
            if in_env_block:
                env_brace_depth += line.count("{") - line.count("}")
                if env_brace_depth <= 0:
                    in_env_block = False
                continue

            # Ignore IAM permissions, addEnvironment(), and CloudFront distribution/origin setup
            if any(p.search(line) for p in IAC_IGNORED_CONSTRUCT_PATTERNS):
                continue

            # Declarative stream origin (e.g. DynamoDB StreamViewType)
            if any(p.search(line) for p in DECLARATIVE_ORIGIN_PATTERNS):
                keywords = self._collect_line_keywords(
                    line, "Origin", DECLARATIVE_ORIGIN_PATTERNS
                )
                self._record_match(unit, "Origin", abs_line, keywords)
                unit.has_provider_evidence = True
                unit.has_strong_coupling_api = True

            # Event-source / trigger wiring (.addEventSource, S3EventSource, addEventNotification, events.Rule)
            if any(p.search(line) for p in STRONG_DESTINATION_HANDLER_PATTERNS):
                keywords = self._collect_line_keywords(
                    line,
                    "Destination",
                    list(STRONG_DESTINATION_HANDLER_PATTERNS)
                    + [STRONG_DESTINATION_PARAM_RE],
                )
                self._record_match(unit, "Destination", abs_line, keywords)
                unit.has_provider_evidence = True
                unit.has_strong_coupling_api = True
                target_match = re.search(
                    r"(?:addEventSource|addEventNotification|addSubscription|Rule)\s*\(\s*([A-Za-z0-9_.$]+)",
                    line,
                )
                if target_match:
                    iac_bindings.append(
                        IaCBinding(
                            file_path=unit.file_path,
                            line=abs_line,
                            binding_type="trigger",
                            channel_name=target_match.group(1),
                            target_handler="",
                            raw_snippet=line.strip(),
                        )
                    )

            # Proprietary orchestration constructs (sfn.StateMachine, tasks.LambdaInvoke, etc.)
            if any(p.search(line) for p in IAC_ORCHESTRATOR_CONSTRUCT_PATTERNS) or any(
                p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS
            ):
                keywords = self._collect_line_keywords(
                    line,
                    "Orchestrator",
                    list(ORCHESTRATOR_CALL_PATTERNS)
                    + list(IAC_ORCHESTRATOR_CONSTRUCT_PATTERNS),
                )
                self._record_match(unit, "Orchestrator", abs_line, keywords)
                unit.has_provider_evidence = True
                unit.has_strong_coupling_api = True

    def classify_function(
        self,
        unit: FunctionUnit,
        iac_bindings: List[IaCBinding],
        is_iac_file: bool = False,
        file_content: str = "",
        repo_has_db_stream: bool = False,
    ) -> None:
        if is_iac_file:
            unit.kind = "iac_construct"
            self._classify_iac_construct_unit(unit, iac_bindings)
            return

        # Skip CDN Edge HTTP header/URI middleware (CloudFront Functions / Lambda@Edge)
        if self._is_cdn_edge_http_middleware(unit):
            return

        is_cfn_cr = self._is_cfn_custom_resource_unit(unit, file_content)
        is_cache_dao = self._is_cache_dao_context(unit.file_path, file_content)
        lines = unit.body.splitlines()
        full_header = f"{' '.join(unit.decorators)} {unit.name}({unit.params})"

        file_has_provider_sdk = bool(
            self.strong_provider_re.search(file_content) or self.step1_re.search(file_content)
        )
        provider_hit_in_unit = bool(
            self.strong_provider_re.search(unit.body)
            or self.step1_re.search(unit.body)
            or file_has_provider_sdk
        )

        # Check if an IaC trigger binds directly to this function name
        matching_bindings = [
            b
            for b in iac_bindings
            if b.target_handler and b.target_handler.lower() == unit.name.lower()
        ]
        if matching_bindings and not is_cfn_cr:
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            for binding in matching_bindings:
                binding_keywords = self._collect_line_keywords(
                    binding.raw_snippet,
                    "Destination",
                    list(STRONG_DESTINATION_HANDLER_PATTERNS)
                    + [STRONG_DESTINATION_PARAM_RE],
                )
                self._record_match(
                    unit, "Destination", unit.start_line, binding_keywords
                )

        # Evaluate signature / parameters / decorators for strong event trigger types
        if not is_cfn_cr and (
            STRONG_DESTINATION_PARAM_RE.search(full_header)
            or any(p.search(full_header) for p in STRONG_DESTINATION_HANDLER_PATTERNS)
        ):
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            header_keywords = self._collect_line_keywords(
                full_header,
                "Destination",
                list(STRONG_DESTINATION_HANDLER_PATTERNS)
                + [STRONG_DESTINATION_PARAM_RE],
            )
            self._record_match(unit, "Destination", unit.start_line, header_keywords)

        if any(p.search(full_header) for p in ORCHESTRATOR_CALL_PATTERNS):
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            header_keywords = self._collect_line_keywords(
                full_header, "Orchestrator", ORCHESTRATOR_CALL_PATTERNS
            )
            self._record_match(
                unit, "Orchestrator", unit.start_line, header_keywords
            )

        # Line-by-line scan inside the function body
        for offset, raw_line in enumerate(lines):
            abs_line = unit.start_line + offset
            line = self._strip_line_comment(raw_line, unit.language)
            if not line.strip():
                continue

            # Ignore read-only storage/database/telemetry queries and HTTP/CDN Origin terminology
            if STORAGE_READ_EXCLUSION_RE.search(line) and not any(
                p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS
            ):
                continue
            if CDN_ORIGIN_TERM_RE.search(line) and not any(
                p.search(line) for p in BROKER_ORIGIN_CALL_PATTERNS + ORCHESTRATOR_CALL_PATTERNS
            ):
                continue

            # Step 5: ORIGIN classification
            # 5A: Direct message/event broker publishing APIs
            has_broker_origin = any(p.search(line) for p in BROKER_ORIGIN_CALL_PATTERNS)
            has_declarative_origin = any(p.search(line) for p in DECLARATIVE_ORIGIN_PATTERNS)
            if not is_cfn_cr and (has_broker_origin or has_declarative_origin):
                origin_patterns = (
                    list(BROKER_ORIGIN_CALL_PATTERNS)
                    + list(DECLARATIVE_ORIGIN_PATTERNS)
                )
                origin_keywords = self._collect_line_keywords(
                    line, "Origin", origin_patterns
                )
                self._record_match(unit, "Origin", abs_line, origin_keywords)
                unit.has_strong_coupling_api = True

            # 5B: Stream-backed entity persistence mutations. A data-modifying call is NOT
            # Event Sourcing by itself: it is an Origin only if the table it writes to is
            # verified to have a change stream enabled (table-level check). Cache DAOs,
            # auxiliary control records, and subclass helper writes remain excluded.
            if (
                not is_cfn_cr
                and repo_has_db_stream
                and not is_cache_dao
                and any(p.search(line) for p in DB_STREAM_MUTATION_PATTERNS)
                and not self._is_non_event_sourced_db_write(unit, lines, offset, file_content)
                and self._write_targets_stream_table(lines, offset, unit, file_content)
            ):
                mutation_keywords = self._collect_line_keywords(
                    line, "Origin", DB_STREAM_MUTATION_PATTERNS
                )
                self._record_match(unit, "Origin", abs_line, mutation_keywords)
                unit.has_verified_stream_origin = True

            # Step 6: DESTINATION classification (subscribing/consuming event triggers)
            has_strong_dest = any(
                p.search(line) for p in STRONG_DESTINATION_HANDLER_PATTERNS
            ) or bool(STRONG_DESTINATION_PARAM_RE.search(line))
            if not is_cfn_cr and has_strong_dest:
                dest_keywords = self._collect_line_keywords(
                    line,
                    "Destination",
                    list(STRONG_DESTINATION_HANDLER_PATTERNS)
                    + [STRONG_DESTINATION_PARAM_RE],
                )
                self._record_match(unit, "Destination", abs_line, dest_keywords)
                unit.has_strong_coupling_api = True

            # Step 7: ORCHESTRATOR classification (Step Functions / Durable Functions / Workflows)
            has_orch_call = any(p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS)
            if has_orch_call:
                orch_keywords = self._collect_line_keywords(
                    line, "Orchestrator", ORCHESTRATOR_CALL_PATTERNS
                )
                self._record_match(unit, "Orchestrator", abs_line, orch_keywords)
                unit.has_strong_coupling_api = True

        unit.has_provider_evidence = (
            provider_hit_in_unit
            or unit.has_strong_coupling_api
            or unit.has_verified_stream_origin
        ) and bool(unit.roles)

    # -------------------------------------------------------------------------
    # STEPS 9–19: Channel Extraction & Cross-Repository Coupling Verification
    # -------------------------------------------------------------------------
    def extract_channels_and_targets(
        self, unit: FunctionUnit, iac_bindings: List[IaCBinding]
    ) -> None:
        channel_literal_re = re.compile(
            r"(?:TopicArn|QueueUrl|QueueName|StreamName|EventBusName|"
            r"StateMachineArn|topic|queue|stream|bus|channel|subject)\s*[:=]\s*"
            r"['\"]([A-Za-z0-9_.:/${}-]+)['\"]",
            re.IGNORECASE,
        )
        env_binding_re = re.compile(
            r"\b(?:os\.environ(?:\.get)?|process\.env|env)\s*[\[\.(]['\"]?([A-Z0-9_]*(?:TOPIC|QUEUE|STREAM|BUS|EVENT|STATE_MACHINE|WORKFLOW)[A-Z0-9_]*)"
        )
        activity_call_re = re.compile(
            r"\b(?:callActivity|CallActivityAsync|callSubOrchestrator|CallSubOrchestratorAsync|"
            r"step\.do|InvokeFunction|invoke)\s*\(\s*['\"]([A-Za-z0-9_.:-]+)['\"]",
            re.IGNORECASE,
        )

        extracted_channels: Set[str] = set()
        for m in channel_literal_re.finditer(unit.body):
            extracted_channels.add(m.group(1).split(":")[-1].split("/")[-1].lower())
        for m in env_binding_re.finditer(unit.body):
            extracted_channels.add(m.group(1).lower())

        for b in iac_bindings:
            if b.target_handler and b.target_handler.lower() == unit.name.lower():
                extracted_channels.add(b.channel_name.split(":")[-1].split("/")[-1].lower())

        if "Origin" in unit.roles:
            unit.outbound_channels.update(extracted_channels)
        if "Destination" in unit.roles:
            unit.inbound_channels.update(extracted_channels)

        for p in DIRECT_INVOCATION_PATTERNS:
            if p.search(unit.body):
                for m in re.finditer(r"['\"]([A-Za-z0-9_.:-]+)['\"]", unit.body):
                    unit.invoked_targets.add(m.group(1).split(":")[-1].lower())

        if "Orchestrator" in unit.roles:
            for m in activity_call_re.finditer(unit.body):
                unit.orchestrated_targets.add(m.group(1).split(":")[-1].lower())

    def link_and_verify_couplings(
        self, functions: List[FunctionUnit], iac_bindings: List[IaCBinding]
    ) -> List[FunctionUnit]:
        """
        Executes Steps 9–19: cross-references Origins, Destinations, and Orchestrators
        across the repository via shared channels, IaC triggers, and direct references,
        or verifies unambiguous provider-specific event/orchestration API usage.
        """
        origins = [f for f in functions if "Origin" in f.roles]
        destinations = [f for f in functions if "Destination" in f.roles]
        has_any_destination = bool(destinations)

        all_func_names = {f.name.lower(): f for f in functions if not f.name.startswith("<")}
        iac_channels = {
            b.channel_name.split(":")[-1].split("/")[-1].lower() for b in iac_bindings
        }

        verified: List[FunctionUnit] = []
        for fn in functions:
            if not fn.roles or not fn.has_provider_evidence:
                continue

            is_linked = False

            # Steps 9–13: Verify ORIGIN against Destinations, IaC channels, or broker API
            if "Origin" in fn.roles:
                shared_dest = any(
                    (fn.outbound_channels & d.inbound_channels)
                    or (d.name.lower() in fn.invoked_targets)
                    for d in destinations
                    if d is not fn
                )
                stream_verified = fn.has_verified_stream_origin and has_any_destination
                if (
                    shared_dest
                    or (fn.outbound_channels & iac_channels)
                    or fn.has_strong_coupling_api
                    or stream_verified
                ):
                    is_linked = True

            # Steps 14–17: Verify DESTINATION against Origins, IaC event sources, or strong trigger API
            if "Destination" in fn.roles:
                shared_orig = any(
                    (fn.inbound_channels & o.outbound_channels)
                    or (fn.name.lower() in o.invoked_targets)
                    for o in origins
                    if o is not fn
                )
                if (
                    shared_orig
                    or (fn.inbound_channels & iac_channels)
                    or fn.has_strong_coupling_api
                ):
                    is_linked = True

            # Steps 18–19: Verify ORCHESTRATOR against referenced functions/activities or workflow API
            if "Orchestrator" in fn.roles:
                linked_tasks = [
                    all_func_names[t]
                    for t in fn.orchestrated_targets
                    if t in all_func_names
                ]
                if linked_tasks or fn.has_strong_coupling_api:
                    is_linked = True

            if is_linked:
                verified.append(fn)

        return verified

    # -------------------------------------------------------------------------
    # STEPS 20–21: Mitigation Check (Adapter / Anti-Corruption Layer Isolation)
    # -------------------------------------------------------------------------
    def evaluate_mitigation_isolation(
        self, coupled_functions: List[FunctionUnit], all_files: List[RepoFile]
    ) -> None:
        """
        Checks whether provider-specific code is isolated in an Adapter / ACL / Ports
        layer and verifies no business-logic module imports its provider types.
        """
        provider_sdk_re = self._compile_keyword_regex(self.kw.get("sdk", []))

        business_imports_blob: List[str] = []
        for rf in all_files:
            if not rf.is_code or self._is_test_file(rf):
                continue
            if self._path_matches_mitigation(rf.path):
                continue
            for line in rf.content.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import ", "from ", "using ", "require(", "const ")) or "import " in stripped:
                    business_imports_blob.append(stripped)

        business_import_text = "\n".join(business_imports_blob)
        business_imports_provider_types = bool(
            provider_sdk_re.search(business_import_text)
            or self.dest_kw_re.search(business_import_text)
        )

        for fn in coupled_functions:
            in_mitigation_layer = self._path_matches_mitigation(fn.file_path) or (
                bool(fn.enclosing_class)
                and any(t in fn.enclosing_class.lower() for t in MITIGATION_TERMS)
            )
            if not in_mitigation_layer:
                fn.is_isolated = False
                continue

            module_stem = Path(fn.file_path).stem
            adapter_imported_with_provider_types = (
                bool(re.search(rf"\b{re.escape(module_stem)}\b", business_import_text))
                and business_imports_provider_types
            )
            fn.is_isolated = not adapter_imported_with_provider_types

    @staticmethod
    def _path_matches_mitigation(file_path: str) -> bool:
        tokens = set(re.split(r"[/\\._-]+", file_path.lower()))
        return bool(tokens & MITIGATION_TERMS)

    # -------------------------------------------------------------------------
    # OUTPUT FORMATTING
    # -------------------------------------------------------------------------
    def build_findings(
        self, coupled_functions: List[FunctionUnit]
    ) -> List[CouplingFinding]:
        """
        Builds deduplicated coupling findings sorted by file path and line number,
        including roles and the keywords that caused each classification.
        """
        role_order = ("Origin", "Destination", "Orchestrator")
        line_roles: Dict[Tuple[str, int], Set[str]] = {}
        line_keywords: Dict[Tuple[str, int], Set[str]] = {}

        for fn in coupled_functions:
            if fn.is_isolated and not self.include_isolated:
                continue

            emitted_any = False
            for role in role_order:
                if role not in fn.roles:
                    continue
                target_lines = fn.matched_lines.get(role) or {fn.start_line}
                role_keyword_map = fn.matched_keywords.get(role, {})
                for ln in target_lines:
                    key = (fn.file_path, ln)
                    line_roles.setdefault(key, set()).add(role)
                    line_keywords.setdefault(key, set()).update(
                        role_keyword_map.get(ln, set())
                    )
                    emitted_any = True

            if not emitted_any and fn.roles:
                key = (fn.file_path, fn.start_line)
                line_roles.setdefault(key, set()).update(fn.roles)
                for role in fn.roles:
                    for kw_set in fn.matched_keywords.get(role, {}).values():
                        line_keywords.setdefault(key, set()).update(kw_set)

        findings: List[CouplingFinding] = []
        for key in sorted(line_roles.keys(), key=lambda item: (item[0], item[1])):
            file_path, line_num = key
            ordered_roles = [r for r in role_order if r in line_roles[key]]
            keywords = sorted(k for k in line_keywords.get(key, set()) if k)
            if not keywords:
                keywords = [f"{ordered_roles[0].lower()}_pattern"]
            findings.append(
                CouplingFinding(
                    file_path=file_path,
                    line=line_num,
                    roles=ordered_roles,
                    keywords=keywords,
                )
            )
        return findings


