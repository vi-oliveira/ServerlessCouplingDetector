from __future__ import annotations

import argparse
import ast
import base64
import concurrent.futures
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Ensure sibling modules (ProviderKeywordsDict.py) can be imported regardless of CWD
SCRIPT_DIR = Path(__file__).resolve().parent
PARENT_ENV_PATH = SCRIPT_DIR.parent / ".env"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ProviderKeywordsDict import PROVIDER_KEYWORDS  # noqa: E402

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

try:
    import tree_sitter_languages  # type: ignore
except ImportError:
    tree_sitter_languages = None


# =============================================================================
# CONSTANTS & LANGUAGE / REGEX DEFINITIONS
# =============================================================================

PROVIDER_ALIASES: Dict[str, str] = {
    "aws": "AWS",
    "amazon": "AWS",
    "amazon web services": "AWS",
    "azure": "AZURE",
    "microsoft azure": "AZURE",
    "gcp": "GCP",
    "google": "GCP",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "ibm": "IBM_CLOUD",
    "ibm cloud": "IBM_CLOUD",
    "oracle": "ORACLE_CLOUD",
    "oracle cloud": "ORACLE_CLOUD",
    "oci": "ORACLE_CLOUD",
    "alibaba": "ALIBABA_CLOUD",
    "alibaba cloud": "ALIBABA_CLOUD",
    "aliyun": "ALIBABA_CLOUD",
    "tencent": "TENCENT_CLOUD",
    "tencent cloud": "TENCENT_CLOUD",
    "huawei": "HUAWEI_CLOUD",
    "huawei cloud": "HUAWEI_CLOUD",
    "cloudflare": "CLOUDFLARE",
    "digitalocean": "DIGITALOCEAN",
    "digital ocean": "DIGITALOCEAN",
    "do": "DIGITALOCEAN",
}

CODE_EXTENSIONS: Dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cs": "csharp",
    ".go": "go",
    ".rb": "ruby",
    ".php": "php",
}

CONFIG_IAC_EXTENSIONS: Set[str] = {
    ".yml",
    ".yaml",
    ".json",
    ".jsonc",
    ".toml",
    ".tf",
    ".hcl",
    ".bicep",
}

IGNORED_DIRS: Set[str] = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    "target",
    ".terraform",
    ".serverless",
    ".aws-sam",
    "vendor",
}

TEST_PATH_SEGMENTS: Set[str] = {
    "test",
    "tests",
    "__tests__",
    "e2e",
    "spec",
    "specs",
    "fixtures",
    "mocks",
    "__mocks__",
}

# Generic programming / data-structure / HTTP / UI words that must NOT act as
# standalone provider evidence when extracted from PROVIDER_KEYWORDS.
GENERIC_STOPWORDS: Set[str] = {
    "action",
    "actions",
    "api",
    "app",
    "async",
    "batch",
    "branch",
    "bucket",
    "buckets",
    "bus",
    "cache",
    "callback",
    "channel",
    "choice",
    "client",
    "cloud",
    "cloudfront",
    "config",
    "configuration",
    "construct",
    "consumer",
    "context",
    "create",
    "data",
    "default",
    "delete",
    "delivery",
    "dispatch",
    "distribution",
    "domain",
    "emit",
    "emitter",
    "end",
    "endpoint",
    "enqueue",
    "environment",
    "error",
    "event",
    "events",
    "execution",
    "fail",
    "filter",
    "flash",
    "flow",
    "function",
    "functions",
    "get",
    "group",
    "handle",
    "handler",
    "header",
    "headers",
    "hook",
    "hooks",
    "host",
    "http",
    "https",
    "id",
    "image",
    "index",
    "input",
    "insert",
    "instance",
    "integration",
    "invoke",
    "item",
    "job",
    "key",
    "keys",
    "lambda",
    "link",
    "list",
    "log",
    "map",
    "match",
    "message",
    "messages",
    "method",
    "mode",
    "model",
    "module",
    "name",
    "next",
    "node",
    "notification",
    "notifications",
    "object",
    "objects",
    "on",
    "operation",
    "option",
    "options",
    "origin",
    "origins",
    "output",
    "parallel",
    "param",
    "params",
    "pass",
    "path",
    "pattern",
    "payload",
    "pipeline",
    "policy",
    "prefix",
    "process",
    "producer",
    "provider",
    "publish",
    "publisher",
    "put",
    "query",
    "queue",
    "queues",
    "read",
    "receive",
    "record",
    "records",
    "region",
    "request",
    "requests",
    "resource",
    "resources",
    "response",
    "responses",
    "result",
    "retry",
    "role",
    "root",
    "route",
    "rule",
    "rules",
    "run",
    "runtime",
    "scan",
    "schedule",
    "scheduled",
    "schema",
    "search",
    "select",
    "send",
    "sender",
    "server",
    "service",
    "services",
    "session",
    "set",
    "source",
    "sources",
    "stack",
    "start",
    "startat",
    "state",
    "states",
    "status",
    "step",
    "steps",
    "storage",
    "store",
    "stream",
    "streams",
    "string",
    "subject",
    "subscribe",
    "subscription",
    "succeed",
    "suffix",
    "sync",
    "table",
    "target",
    "targets",
    "task",
    "tasks",
    "template",
    "time",
    "timer",
    "timeout",
    "token",
    "topic",
    "topics",
    "transition",
    "tree",
    "trie",
    "trigger",
    "triggers",
    "type",
    "update",
    "url",
    "user",
    "util",
    "utils",
    "value",
    "values",
    "version",
    "wait",
    "web",
    "webhook",
    "worker",
    "workflow",
    "workflows",
    "write",
}

# Frontend UI directories & framework imports (never serverless backend event handlers)
FRONTEND_PATH_SEGMENTS: Set[str] = {
    "admin-ui",
    "frontend",
    "front-end",
    "web-ui",
    "webui",
    "client",
    "components",
    "hooks",
    "pages",
    "views",
    "styles",
    "public",
}

FRONTEND_IMPORT_RE = re.compile(
    r"""(?:from\s+['"](?:react|react-dom|vue|@angular|svelte|@cloudscape-design|@mui|antd|next)(?:/[^'"]*)?['"]|"""
    r"""require\s*\(\s*['"](?:react|react-dom|vue|@angular|svelte|@cloudscape-design|@mui|antd)['"]\s*\))"""
)

# IaC-in-code markers (AWS CDK, Pulumi, CDKTF)
IAC_CODE_IMPORT_RE = re.compile(
    r"""(?:from\s+['"](?:aws-cdk-lib|@aws-cdk/|constructs|@pulumi/|cdktf)(?:[^'"]*)?['"]|"""
    r"""require\s*\(\s*['"](?:aws-cdk-lib|@aws-cdk/|constructs|@pulumi/|cdktf)(?:[^'"]*)?['"]\s*\)|"""
    r"""^\s*(?:import|from)\s+(?:aws_cdk|constructs|pulumi|cdktf)\b)""",
    re.MULTILINE,
)

# CloudFormation Custom Resource lifecycle handlers (deployment-time hooks, not runtime events)
CFN_CUSTOM_RESOURCE_RE = re.compile(
    r"\b(?:CloudFormationCustomResourceEvent|CloudFormationCustomResourceCreateEvent|"
    r"CloudFormationCustomResourceUpdateEvent|CloudFormationCustomResourceDeleteEvent|"
    r"CloudFormationCustomResourceResponse|cfnresponse|cfn-response)\b"
)

# Read-only storage, database, and telemetry query operations (do NOT emit events)
STORAGE_READ_EXCLUSION_RE = re.compile(
    r"\b(?:GetObjectCommand|HeadObjectCommand|ListObjectsCommand|ListObjectsV2Command|"
    r"getObject|headObject|listObjects|listObjectsV2|getSignedUrl|"
    r"download_file|download_fileobj|download_as_bytes|download_as_text|download_to_filename|"
    r"GetCommand|BatchGetCommand|TransactGetCommand|GetItemCommand|BatchGetItemCommand|"
    r"TransactGetItemsCommand|QueryCommand|ScanCommand|getItem|batchGetItem|get_item|batch_get_item|"
    r"GetMetricDataCommand|GetMetricStatisticsCommand|ListMetricsCommand|"
    r"GetQueryResultsCommand|StartQueryCommand|DescribeAlarmsCommand|"
    r"getMetricData|getMetricStatistics|get_metric_data|get_metric_statistics)\b"
)

# CDN / HTTP "Origin" identifiers (image/HTTP origin server, NOT event sourcing producer)
CDN_ORIGIN_TERM_RE = re.compile(
    r"\b(?:OriginFetcher|ImageOrigin|S3Origin|HttpOrigin|OriginGroup|OriginRequestPolicy|"
    r"OriginAccessIdentity|OriginAccessControl|originUrl|originHost|originPath|originId|"
    r"originHeaders|fetchOrigin|getOrigin|Access-Control-Allow-Origin)\b",
    re.IGNORECASE,
)

# Step 5A: Direct Message / Event Broker Publishing APIs (always Origin)
BROKER_ORIGIN_CALL_PATTERNS: List[re.Pattern[str]] = [
    # AWS SDK v3 messaging, event bus, and stream commands
    re.compile(
        r"\bnew\s+(?:PublishCommand|PublishBatchCommand|SendMessageCommand|"
        r"SendMessageBatchCommand|PutEventsCommand|PutRecordCommand|PutRecordsCommand)\s*\("
    ),
    # Provider-specific publisher / broker client calls
    re.compile(
        r"\b(?:sns|sqs|eventbridge|events|kinesis|pubsub|servicebus|eventgrid|kafka|mqtt|nats|rabbitmq|amqp)"
        r"[A-Za-z0-9_.]*\.(?:publish|publishBatch|publishMessage|publishMessages|"
        r"sendMessage|send_message|sendBatch|send_batch|sendMessages|send_messages|"
        r"putEvents|put_events|putEvent|put_event|putRecord|put_record|putRecords|put_records|"
        r"putMessages|enqueue|produce)\s*\(",
        re.IGNORECASE,
    ),
    # PascalCase / snake_case provider SDK methods
    re.compile(
        r"\b(?:publishBatch|publishMessage|publishMessages|"
        r"sendMessage|send_message|sendBatch|send_batch|"
        r"putEvents|put_events|PutEvents|putEvent|put_event|"
        r"putRecord|put_record|PutRecord|putRecords|put_records|PutRecords|"
        r"putMessages|PutMessages|RaiseEventAsync)\s*\("
    ),
]

# Step 5B: Database State-Mutation APIs (Origin ONLY when verified against an active DB Change Stream)
DB_STREAM_MUTATION_PATTERNS: List[re.Pattern[str]] = [
    re.compile(
        r"\bnew\s+(?:PutCommand|UpdateCommand|DeleteCommand|BatchWriteCommand|TransactWriteCommand|"
        r"PutItemCommand|UpdateItemCommand|DeleteItemCommand|BatchWriteItemCommand|"
        r"TransactWriteItemsCommand)\s*\("
    ),
    re.compile(
        r"\b(?:dynamo|dynamodb|ddb|docClient|documentClient)"
        r"[A-Za-z0-9_.]*\.(?:put|update|delete|batchWrite|transactWrite|"
        r"putItem|updateItem|deleteItem|batchWriteItem|transactWriteItems|"
        r"put_item|update_item|delete_item|batch_write_item|transact_write_items)\s*\(",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:putItem|updateItem|deleteItem|batchWriteItem|transactWriteItems|"
        r"put_item|update_item|delete_item|batch_write_item|transact_write_items)\s*\("
    ),
]

# Sentinel / control-record markers in single-table DynamoDB DAOs (not domain event mutations)
DB_CONTROL_RECORD_CONTEXT_RE = re.compile(
    r"(?:\b(?:DEFAULT_POLICY|DEFAULT_POLICY_KEY|DEFAULT_POLICY_PK|DEFAULT_POLICY_SK|"
    r"DEFAULT_KEY|DEFAULT_MARKER|DEFAULT_RECORD|DEFAULT_ITEM|"
    r"CONTROL_RECORD|CONTROL_ITEM|LOCK_KEY|SENTINEL|MUTEX|SINGLETON|defaultPolicyKey)\b|"
    r"['\"](?:DEFAULT|DEFAULT_POLICY|CONTROL|LOCK|UNIQUE)#?['\"])",
    re.IGNORECASE,
)

# --- Table-level verification of DB-stream Origins (Step 5B) -----------------
# A plain data-modifying call (Put/Update/Delete) is NOT event sourcing by itself.
# It only emits an event when the table it writes to has a change stream enabled.
STREAM_IN_BLOCK_RE = re.compile(
    r"\bstream\s*[:=]|\bStreamViewType\b|\bStreamSpecification\b|"
    r"\bstream_specification\b|\bstream_view_type\b|\bstream_enabled\b"
)
# CDK / Pulumi style table constructs (TS/JS/Python): new dynamodb.Table(...), dynamodb.Table(...)
IAC_TABLE_CONSTRUCT_RE = re.compile(r"(?:\bnew\s+)?(?:\w+\.)*(?:Table|TableV2|GlobalTable)\s*\(")
# CloudFormation / SAM / Terraform table declarations
CONFIG_TABLE_DECL_RE = re.compile(
    r"AWS::DynamoDB::(?:Table|GlobalTable)|AWS::Serverless::SimpleTable|"
    r"resource\s+\"aws_dynamodb_table\"|\"aws_dynamodb_table\""
)
CONFIG_STREAM_RE = re.compile(
    r"StreamSpecification|stream_enabled|stream_view_type|StreamViewType"
)
TABLE_NAME_EXPR_RE = re.compile(
    r"\b(?:TableName|tableName|table_name)\b(?:\s*[:=]\s*([^,\n}]+))?"
)
PY_TABLE_RESOURCE_RE = re.compile(r"\.Table\(\s*([^)\n]+)\)")
ENV_ALIAS_RE = re.compile(r"\b([A-Z][A-Z0-9_]{2,})\b['\"]?\s*[:=]\s*(.+)$")
# Tokens that carry no information about WHICH table is meant
TABLE_GENERIC_TOKENS: Set[str] = {
    "process", "env", "this", "self", "table", "tables", "name", "const", "config",
    "environment", "environ", "getenv", "get", "ddb", "dynamo", "dynamodb", "aws",
    "props", "dao", "the", "stack", "arn", "ref", "scope", "args", "undefined",
    "string", "null", "none", "default", "new", "var", "let",
}

DECLARATIVE_ORIGIN_PATTERNS: List[re.Pattern[str]] = [
    re.compile(
        r"\b(?:dynamoStream|stream)\s*:\s*(?:dynamodb\.)?StreamViewType\.(?:NEW_IMAGE|NEW_AND_OLD_IMAGES|KEYS_ONLY|OLD_IMAGE)\b"
    ),
]

# Step 6: Event Destination signatures, typed events, decorators, and trigger bindings
STRONG_DESTINATION_PARAM_RE = re.compile(
    r"\b(?:SNSEvent|SQSEvent|S3Event|DynamoDBStreamEvent|KinesisStreamEvent|"
    r"EventBridgeEvent|ScheduledEvent|MSKEvent|SelfManagedKafkaEvent|"
    r"EventGridEvent|ServiceBusReceivedMessage|CloudEvent|PubsubMessage|"
    r"StorageObjectData|snsEvent|sqsEvent|s3Event|dynamoEvent|kinesisEvent|"
    r"eventGridEvent|pubsubMessage|storageObjectData)\b"
)

STRONG_DESTINATION_HANDLER_PATTERNS: List[re.Pattern[str]] = [
    # CDK / IaC event source & trigger bindings
    re.compile(
        r"(?:\.addEventSource\s*\(|"
        r"\.addEventNotification\s*\(|"
        r"\.addSubscription\s*\(|"
        r"\bnew\s+(?:Dynamo|S3|Sqs|Sns|Kinesis|Kafka|ManagedKafka|SelfManagedKafka)EventSource\s*\(|"
        r"\bnew\s+(?:events\.)?Rule\s*\(|"
        r"\bnew\s+(?:lambda\.)?EventSourceMapping\s*\()"
    ),
    # Framework decorators, attributes, and provider trigger bindings
    re.compile(
        r"(?:@(?:functions_framework\.cloud_event|cloud_event|event_handler|"
        r"service_bus_topic_trigger|service_bus_queue_trigger|event_grid_trigger|"
        r"blob_trigger|queue_trigger|cosmos_db_trigger|event_hub_trigger)|"
        r"\[(?:ServiceBusTrigger|EventGridTrigger|QueueTrigger|BlobTrigger|"
        r"CosmosDBTrigger|EventHubTrigger)\b|"
        r"\b(?:onMessagePublished|onObjectFinalized|onObjectArchived|onObjectDeleted|"
        r"onDocumentCreated|onDocumentUpdated|onDocumentDeleted|"
        r"receive_message|receiveMessage|consumeMessage)\s*\(|"
        r"\b(?:async\s+)?queue\s*\(\s*batch\b|\b(?:async\s+)?scheduled\s*\(\s*controller\b)"
    ),
]

# Step 7: Proprietary orchestration APIs and workflow primitives
ORCHESTRATOR_CALL_PATTERNS: List[re.Pattern[str]] = [
    re.compile(
        r"\b(?:new\s+(?:StartExecutionCommand|StartSyncExecutionCommand|"
        r"SendTaskSuccessCommand|SendTaskFailureCommand|SendTaskHeartbeatCommand|"
        r"StopExecutionCommand)\s*\(|"
        r"\b(?:StartExecution|start_execution|StartSyncExecution|start_sync_execution|"
        r"SendTaskSuccess|send_task_success|SendTaskFailure|send_task_failure|"
        r"StartNewAsync|ScheduleNewOrchestrationInstanceAsync|"
        r"callActivity|CallActivityAsync|callSubOrchestrator|CallSubOrchestratorAsync|"
        r"createTimer|CreateTimer|waitForExternalEvent|WaitForExternalEvent|"
        r"continueAsNew|ContinueAsNew|TerminateInstanceAsync|"
        r"executions\.create|CreateIntegrationInstance|ExecuteIntegration|"
        r"step\.do|step\.sleep|step\.sleepUntil|step\.waitForEvent|"
        r"WorkflowEntrypoint|OrchestrationTrigger|DurableOrchestrationContext|"
        r"IDurableOrchestrationContext|TaskOrchestrationContext|DurableTaskClient|"
        r"SFNClient|StepFunctionsClient)\b)"
    ),
]

# IaC construct lines that represent non-trigger infrastructure wiring (must be ignored)
IAC_IGNORED_CONSTRUCT_PATTERNS: List[re.Pattern[str]] = [
    re.compile(r"\b(?:PolicyStatement|addToRolePolicy|ManagedPolicy|Role|ServicePrincipal)\b"),
    re.compile(r"\.grant[A-Z]\w*\s*\("),
    re.compile(r"\b(?:addEnvironment|environment\s*:)\b"),
    re.compile(
        r"\b(?:CloudFrontWebDistribution|CloudFrontToApiGatewayToLambda|cloudfront\.Distribution|"
        r"S3Origin|HttpOrigin|OriginGroup|OriginRequestPolicy|CachePolicy|ResponseHeadersPolicy)\b"
    ),
]

# Direct function-to-function invocation patterns (Steps 13 & 17)
DIRECT_INVOCATION_PATTERNS: List[re.Pattern[str]] = [
    re.compile(
        r"(?:\bnew\s+InvokeCommand\s*\(|\.(?:invoke|invokeAsync)\s*\(|"
        r"\b(?:InvokeFunction|invoke_function|invokeAction|fn\s+invoke)\s*\()",
        re.IGNORECASE,
    ),
]

# Step 21: Adapter / Anti-Corruption Layer / Ports isolation terms
MITIGATION_TERMS: Set[str] = {
    "adapter",
    "adapters",
    "acl",
    "anticorruption",
    "anti_corruption",
    "port",
    "ports",
    "gateway",
    "gateways",
    "infrastructure",
    "infra",
    "wrapper",
    "wrappers",
    "bridge",
    "bridges",
    "connector",
    "connectors",
    "driver",
    "drivers",
    "provider",
    "providers",
}


# =============================================================================
# DATA STRUCTURES
# =============================================================================


@dataclass
class RepoFile:
    path: str
    sha: str
    size: int
    content: str = ""

    @property
    def extension(self) -> str:
        return Path(self.path).suffix.lower()

    @property
    def language(self) -> Optional[str]:
        return CODE_EXTENSIONS.get(self.extension)

    @property
    def is_code(self) -> bool:
        return self.extension in CODE_EXTENSIONS

    @property
    def is_config_or_iac(self) -> bool:
        return self.extension in CONFIG_IAC_EXTENSIONS or Path(self.path).name.lower() in {
            "dockerfile",
            "samconfig.toml",
            "wrangler.toml",
        }


@dataclass
class FunctionUnit:
    file_path: str
    language: str
    name: str
    kind: str  # function, method, lambda, orchestration_definition, iac_construct
    start_line: int
    end_line: int
    params: str
    decorators: List[str]
    body: str
    enclosing_class: Optional[str] = None
    roles: Set[str] = field(default_factory=set)
    matched_lines: Dict[str, Set[int]] = field(
        default_factory=lambda: {"Origin": set(), "Destination": set(), "Orchestrator": set()}
    )
    outbound_channels: Set[str] = field(default_factory=set)
    inbound_channels: Set[str] = field(default_factory=set)
    invoked_targets: Set[str] = field(default_factory=set)
    orchestrated_targets: Set[str] = field(default_factory=set)
    has_provider_evidence: bool = False
    has_strong_coupling_api: bool = False
    has_verified_stream_origin: bool = False
    is_isolated: bool = False


@dataclass
class IaCBinding:
    file_path: str
    line: int
    binding_type: str  # trigger, orchestration, resource
    channel_name: str
    target_handler: str
    raw_snippet: str


# =============================================================================
# ENVIRONMENT & ARGUMENT HELPERS
# =============================================================================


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


# =============================================================================
# STEP 2: AST PARSER + LANGUAGE-SPECIFIC REGEX FALLBACKS
# =============================================================================


class FunctionExtractor:
    """
    Extracts functions, methods, lambdas, and decorators using ASTs first,
    falling back to language-specific regex scanners when parsing fails.
    """

    @classmethod
    def extract(cls, repo_file: RepoFile) -> List[FunctionUnit]:
        lang = repo_file.language
        if not lang or not repo_file.content.strip():
            return []

        if lang == "python":
            try:
                return cls._extract_python_ast(repo_file)
            except SyntaxError:
                return cls._extract_python_regex_fallback(repo_file)

        if tree_sitter_languages is not None:
            try:
                units = cls._extract_tree_sitter_ast(repo_file)
                if units:
                    return units
            except Exception:
                pass

        if lang in {"javascript", "typescript", "java", "csharp", "go", "php"}:
            return cls._extract_brace_language_regex(repo_file)
        if lang == "ruby":
            return cls._extract_ruby_regex(repo_file)
        return []

    @staticmethod
    def _extract_python_ast(repo_file: RepoFile) -> List[FunctionUnit]:
        source = repo_file.content
        lines = source.splitlines()
        tree = ast.parse(source, filename=repo_file.path)
        units: List[FunctionUnit] = []

        class Visitor(ast.NodeVisitor):
            def __init__(self) -> None:
                self.class_stack: List[str] = []

            def visit_ClassDef(self, node: ast.ClassDef) -> None:
                self.class_stack.append(node.name)
                self.generic_visit(node)
                self.class_stack.pop()

            def _record_func(
                self, node: ast.FunctionDef | ast.AsyncFunctionDef, kind: str
            ) -> None:
                decorator_lines: List[str] = []
                start_line = node.lineno
                for dec in node.decorator_list:
                    dec_start = getattr(dec, "lineno", node.lineno)
                    dec_end = getattr(dec, "end_lineno", dec_start)
                    start_line = min(start_line, dec_start)
                    decorator_lines.append("\n".join(lines[dec_start - 1 : dec_end]))

                end_line = getattr(node, "end_lineno", node.lineno)
                params_str = ast.unparse(node.args) if hasattr(ast, "unparse") else ""
                body_text = "\n".join(lines[start_line - 1 : end_line])

                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language="python",
                        name=node.name,
                        kind=kind,
                        start_line=start_line,
                        end_line=end_line,
                        params=params_str,
                        decorators=decorator_lines,
                        body=body_text,
                        enclosing_class=self.class_stack[-1] if self.class_stack else None,
                    )
                )
                self.generic_visit(node)

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                kind = "method" if self.class_stack else "function"
                self._record_func(node, kind)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                kind = "method" if self.class_stack else "function"
                self._record_func(node, kind)

            def visit_Lambda(self, node: ast.Lambda) -> None:
                start_line = node.lineno
                end_line = getattr(node, "end_lineno", start_line)
                params_str = ast.unparse(node.args) if hasattr(ast, "unparse") else ""
                body_text = "\n".join(lines[start_line - 1 : end_line])
                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language="python",
                        name=f"<lambda@L{start_line}>",
                        kind="lambda",
                        start_line=start_line,
                        end_line=end_line,
                        params=params_str,
                        decorators=[],
                        body=body_text,
                        enclosing_class=self.class_stack[-1] if self.class_stack else None,
                    )
                )
                self.generic_visit(node)

        Visitor().visit(tree)
        return units

    @staticmethod
    def _extract_tree_sitter_ast(repo_file: RepoFile) -> List[FunctionUnit]:
        lang_map = {
            "javascript": "javascript",
            "typescript": "typescript",
            "java": "java",
            "csharp": "c_sharp",
            "go": "go",
            "ruby": "ruby",
            "php": "php",
        }
        ts_lang = lang_map.get(repo_file.language or "")
        if not ts_lang:
            return []
        parser = tree_sitter_languages.get_parser(ts_lang)
        source_bytes = repo_file.content.encode("utf-8", errors="replace")
        tree = parser.parse(source_bytes)
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []

        func_node_types = {
            "function_declaration",
            "function_expression",
            "arrow_function",
            "method_definition",
            "method_declaration",
            "constructor_declaration",
            "local_function_statement",
            "lambda_expression",
            "method",
        }

        def walk(node, current_class: Optional[str] = None) -> None:
            if node.type in {"class_declaration", "class_definition", "class"}:
                name_node = node.child_by_field_name("name")
                if name_node:
                    current_class = source_bytes[name_node.start_byte : name_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )

            if node.type in func_node_types:
                start_line = node.start_point[0] + 1
                end_line = node.end_point[0] + 1
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = source_bytes[name_node.start_byte : name_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )
                else:
                    name = f"<anonymous@L{start_line}>"
                params_node = node.child_by_field_name("parameters")
                params = (
                    source_bytes[params_node.start_byte : params_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )
                    if params_node
                    else ""
                )
                body_text = "\n".join(lines[start_line - 1 : end_line])
                kind = "lambda" if "lambda" in node.type or "arrow" in node.type else (
                    "method" if current_class else "function"
                )
                units.append(
                    FunctionUnit(
                        file_path=repo_file.path,
                        language=repo_file.language or "",
                        name=name,
                        kind=kind,
                        start_line=start_line,
                        end_line=end_line,
                        params=params,
                        decorators=[],
                        body=body_text,
                        enclosing_class=current_class,
                    )
                )

            for child in node.children:
                walk(child, current_class)

        walk(tree.root_node)
        return units

    @staticmethod
    def _extract_python_regex_fallback(repo_file: RepoFile) -> List[FunctionUnit]:
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []
        def_re = re.compile(r"^(\s*)(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)")
        idx = 0
        while idx < len(lines):
            match = def_re.match(lines[idx])
            if not match:
                idx += 1
                continue
            indent = len(match.group(1))
            name = match.group(2)
            params = match.group(3)
            start_line = idx + 1
            decorators: List[str] = []
            back = idx - 1
            while back >= 0 and lines[back].strip().startswith("@"):
                decorators.insert(0, lines[back].strip())
                start_line = back + 1
                back -= 1

            end_idx = idx + 1
            while end_idx < len(lines):
                stripped = lines[end_idx].strip()
                if stripped and not stripped.startswith("#"):
                    cur_indent = len(lines[end_idx]) - len(lines[end_idx].lstrip())
                    if cur_indent <= indent:
                        break
                end_idx += 1

            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language="python",
                    name=name,
                    kind="function",
                    start_line=start_line,
                    end_line=end_idx,
                    params=params,
                    decorators=decorators,
                    body="\n".join(lines[start_line - 1 : end_idx]),
                )
            )
            idx = end_idx
        return units

    @staticmethod
    def _extract_brace_language_regex(repo_file: RepoFile) -> List[FunctionUnit]:
        """Language-specific regex + brace-balance extractor for JS/TS/Java/C#/Go/PHP."""
        lang = repo_file.language or ""
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []

        patterns_by_lang: Dict[str, re.Pattern[str]] = {
            "javascript": re.compile(
                r"(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)|"
                r"(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>|"
                r"^\s*(?:async\s+)?([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{\s*$"
            ),
            "typescript": re.compile(
                r"(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*(?:<[^>]+>)?\s*\(([^)]*)\)|"
                r"(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=\s*(?:async\s+)?\(([^)]*)\)\s*(?::[^=]+)?=>|"
                r"^\s*(?:public|private|protected|static|async|\s)*([A-Za-z_$][\w$]*)\s*(?:<[^>]+>)?\s*\(([^)]*)\)\s*(?::.*)?\{\s*$"
            ),
            "java": re.compile(
                r"^\s*(?:public|private|protected|static|final|synchronized|abstract|\s)+"
                r"(?:<[^>]+>\s+)?[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:throws\s+[\w.,\s]+)?\{"
            ),
            "csharp": re.compile(
                r"^\s*(?:public|private|protected|internal|static|async|virtual|override|\s)+"
                r"[\w<>\[\], ?]+\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{"
            ),
            "go": re.compile(
                r"^\s*func\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*\(([^)]*)\)"
            ),
            "php": re.compile(
                r"^\s*(?:public|private|protected|static|\s)*function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)"
            ),
        }

        sig_re = patterns_by_lang.get(lang)
        if not sig_re:
            return units

        control_keywords = {"if", "for", "while", "switch", "catch", "else", "try"}

        for i, line in enumerate(lines):
            m = sig_re.search(line)
            if not m:
                continue
            groups = [g for g in m.groups() if g is not None]
            name = groups[0] if groups else f"<anon@L{i + 1}>"
            params = groups[1] if len(groups) > 1 else ""
            if name in control_keywords:
                continue

            start_line = i + 1
            decorators: List[str] = []
            back = i - 1
            while back >= 0 and lines[back].strip().startswith(("@", "[")):
                decorators.insert(0, lines[back].strip())
                start_line = back + 1
                back -= 1

            brace_depth = 0
            opened = False
            end_line = i + 1
            for j in range(i, len(lines)):
                brace_depth += lines[j].count("{") - lines[j].count("}")
                if lines[j].count("{") > 0:
                    opened = True
                end_line = j + 1
                if opened and brace_depth <= 0:
                    break

            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language=lang,
                    name=name,
                    kind="function",
                    start_line=start_line,
                    end_line=end_line,
                    params=params,
                    decorators=decorators,
                    body="\n".join(lines[start_line - 1 : end_line]),
                )
            )
        return units

    @staticmethod
    def _extract_ruby_regex(repo_file: RepoFile) -> List[FunctionUnit]:
        lines = repo_file.content.splitlines()
        units: List[FunctionUnit] = []
        def_re = re.compile(r"^\s*def\s+([A-Za-z_]\w*[!?=]?)(?:\(([^)]*)\))?")
        for i, line in enumerate(lines):
            m = def_re.match(line)
            if not m:
                continue
            name = m.group(1)
            params = m.group(2) or ""
            end_line = len(lines)
            for j in range(i + 1, len(lines)):
                if re.match(r"^\s*end\b", lines[j]):
                    end_line = j + 1
                    break
            units.append(
                FunctionUnit(
                    file_path=repo_file.path,
                    language="ruby",
                    name=name,
                    kind="function",
                    start_line=i + 1,
                    end_line=end_line,
                    params=params,
                    decorators=[],
                    body="\n".join(lines[i:end_line]),
                )
            )
        return units


# =============================================================================
# MAIN COUPLING ANALYZER (STEPS 1–21)
# =============================================================================


class ServerlessCouplingAnalyzer:
    def __init__(
        self,
        owner: str,
        repo: str,
        commit_sha: str,
        provider: str,
        include_isolated: bool = False,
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
                unit.roles.add("Origin")
                unit.matched_lines["Origin"].add(abs_line)
                unit.has_provider_evidence = True
                unit.has_strong_coupling_api = True

            # Event-source / trigger wiring (.addEventSource, S3EventSource, addEventNotification, events.Rule)
            if any(p.search(line) for p in STRONG_DESTINATION_HANDLER_PATTERNS):
                unit.roles.add("Destination")
                unit.matched_lines["Destination"].add(abs_line)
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
            if re.search(
                r"\b(?:new\s+(?:sfn\.)?StateMachine|CfnStateMachine|sfn\.Chain\.start|"
                r"new\s+tasks\.(?:LambdaInvoke|StepFunctionsStartExecution|SnsPublish|"
                r"SqsSendMessage|EventBridgePutEvents))\b",
                line,
            ) or any(p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS):
                unit.roles.add("Orchestrator")
                unit.matched_lines["Orchestrator"].add(abs_line)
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
        iac_triggered = any(
            b.target_handler and b.target_handler.lower() == unit.name.lower()
            for b in iac_bindings
        )
        if iac_triggered and not is_cfn_cr:
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            unit.roles.add("Destination")
            unit.matched_lines["Destination"].add(unit.start_line)

        # Evaluate signature / parameters / decorators for strong event trigger types
        if not is_cfn_cr and (
            STRONG_DESTINATION_PARAM_RE.search(full_header)
            or any(p.search(full_header) for p in STRONG_DESTINATION_HANDLER_PATTERNS)
        ):
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            unit.roles.add("Destination")
            unit.matched_lines["Destination"].add(unit.start_line)

        if any(p.search(full_header) for p in ORCHESTRATOR_CALL_PATTERNS):
            provider_hit_in_unit = True
            unit.has_strong_coupling_api = True
            unit.roles.add("Orchestrator")
            unit.matched_lines["Orchestrator"].add(unit.start_line)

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
                unit.roles.add("Origin")
                unit.matched_lines["Origin"].add(abs_line)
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
                unit.roles.add("Origin")
                unit.matched_lines["Origin"].add(abs_line)
                unit.has_verified_stream_origin = True

            # Step 6: DESTINATION classification (subscribing/consuming event triggers)
            has_strong_dest = any(
                p.search(line) for p in STRONG_DESTINATION_HANDLER_PATTERNS
            ) or bool(STRONG_DESTINATION_PARAM_RE.search(line))
            if not is_cfn_cr and has_strong_dest:
                unit.roles.add("Destination")
                unit.matched_lines["Destination"].add(abs_line)
                unit.has_strong_coupling_api = True

            # Step 7: ORCHESTRATOR classification (Step Functions / Durable Functions / Workflows)
            has_orch_call = any(p.search(line) for p in ORCHESTRATOR_CALL_PATTERNS)
            if has_orch_call:
                unit.roles.add("Orchestrator")
                unit.matched_lines["Orchestrator"].add(abs_line)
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
    def format_permalinks(self, coupled_functions: List[FunctionUnit]) -> List[str]:
        """
        Formats deduplicated GitHub permalinks sorted by file path and line number:
        https://github.com/owner/repo/blob/<sha>/path/to/file#L11 (Orchestrator)
        """
        role_order = ("Origin", "Destination", "Orchestrator")
        line_roles: Dict[Tuple[str, int], Set[str]] = {}

        for fn in coupled_functions:
            if fn.is_isolated and not self.include_isolated:
                continue

            emitted_any = False
            for role in role_order:
                if role not in fn.roles:
                    continue
                target_lines = fn.matched_lines.get(role) or {fn.start_line}
                for ln in target_lines:
                    line_roles.setdefault((fn.file_path, ln), set()).add(role)
                    emitted_any = True

            if not emitted_any and fn.roles:
                line_roles.setdefault((fn.file_path, fn.start_line), set()).update(fn.roles)

        formatted_lines: List[str] = []
        for (file_path, line_num) in sorted(line_roles.keys(), key=lambda x: (x[0], x[1])):
            ordered_roles = [r for r in role_order if r in line_roles[(file_path, line_num)]]
            role_label = ", ".join(ordered_roles)
            permalink = (
                f"https://github.com/{self.owner}/{self.repo}/blob/"
                f"{self.commit_sha}/{file_path}#L{line_num} ({role_label})"
            )
            formatted_lines.append(permalink)

        return formatted_lines


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================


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