from typing import Dict, List, Set
import re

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

IAC_ORCHESTRATOR_CONSTRUCT_PATTERNS: List[re.Pattern[str]] = [
    re.compile(
        r"\b(?:new\s+(?:sfn\.)?StateMachine|CfnStateMachine|sfn\.Chain\.start|"
        r"new\s+tasks\.(?:LambdaInvoke|StepFunctionsStartExecution|SnsPublish|"
        r"SqsSendMessage|EventBridgePutEvents))\b"
    ),
]

ROLE_EVIDENCE_CATEGORIES = {
    "Origin": (
        "event_sources",
        "event_types",
        "event_triggers",
        "messaging",
        "orchestration",
        "orchestration_terms",
        "sdk",
        "configuration",
    ),
    "Destination": (
        "event_sources",
        "event_types",
        "event_triggers",
        "messaging",
        "orchestration",
        "orchestration_terms",
        "sdk",
        "configuration",
    ),
    "Orchestrator": (
        "event_sources",
        "event_types",
        "event_triggers",
        "messaging",
        "orchestration",
        "orchestration_terms",
        "sdk",
        "configuration",
    ),
}

EVIDENCE_TOKEN_NOISE: Set[str] = {
    "async",
    "await",
    "class",
    "const",
    "def",
    "default",
    "export",
    "from",
    "function",
    "import",
    "let",
    "new",
    "return",
    "self",
    "super",
    "this",
    "var",
}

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


