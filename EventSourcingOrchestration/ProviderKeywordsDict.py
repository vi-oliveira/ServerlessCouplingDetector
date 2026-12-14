
PROVIDER_KEYWORDS = {
    # =========================================================
    # 1. AMAZON WEB SERVICES (AWS)
    # =========================================================
    "AWS": {
        "provider_names": [
            "AWS", "Amazon Web Services", "Amazon"
        ],

        "faas": [
            "AWS Lambda", "LambdaFunction",
            "aws_lambda_function", "AWS::Lambda::Function",
            "lambda_handler", "LambdaContext"
        ],

        "event_types": [
            "DynamoDBStreamEvent", "SNSEvent", "S3Event",
            "SQSEvent", "ScheduledEvent", "EventBridgeEvent",
            "KinesisStreamEvent", "MSKEvent",
            "APIGatewayProxyEvent", "APIGatewayV2HTTPEvent",
            "CloudWatchEvent", "CloudWatchLogsEvent",
            "LambdaFunctionUrlEvent", "ALBEvent",
            "KafkaEvent", "IoTEvent"
        ],

        "event_sources": [
            "DynamoDB Streams", "dynamoStream", "StreamViewType",
            "S3 Event Notifications", "SNS", "SQS", "EventBridge",
            "Kinesis Data Streams", "Amazon MSK",
            "CloudWatch Events", "API Gateway",
            "AWS IoT Core", "Cognito", "SES", "CodeCommit"
        ],

        "event_triggers": [
            "DynamoEventSource", "DynamoDBEventSource", "addEventSource",
            "S3Event", "S3EventSource", "SQSMapping", "SqsEventSource",
            "EventSourceMapping", "SNSTrigger", "SnsEventSource",
            "KinesisTrigger", "KinesisEventSource",
            "Schedule", "EventPattern",
            "AWS::Lambda::EventSourceMapping",
            "AWS::Events::Rule",
            "s3:ObjectCreated:*", "s3:ObjectRemoved:*",
            "dynamodb:NewImage", "dynamodb:OldImage",
            "StreamViewType.NEW_IMAGE", "StreamViewType.NEW_AND_OLD_IMAGES",
            "StreamViewType.KEYS_ONLY"
        ],

        "messaging": [
            "Amazon SNS", "SNSClient", "publish",
            "Amazon SQS", "SQSClient", "send_message",
            "receive_message", "Amazon EventBridge",
            "PutEvents", "PutRule", "PutTargets",
            "Amazon Kinesis", "KinesisClient",
            "PutRecord", "PutRecords",
            "Amazon MSK", "KafkaProducer", "KafkaConsumer"
        ],

        "orchestration": [
            "AWS Step Functions", "Step Functions",
            "Amazon States Language", "ASL",
            "StateMachine", "StateMachineArn",
            "AWS::StepFunctions::StateMachine",
            "StartExecution", "StartSyncExecution",
            "SendTaskSuccess", "SendTaskFailure",
            "Wait", "Choice", "Parallel",
            "Map", "Task", "Pass", "Succeed", "Fail"
        ],

        "orchestration_terms": [
            "SFNClient", "StepFunctionsClient",
            "states:startExecution",
            "states:StartExecution",
            "arn:aws:states",
            "states:waitForTaskToken",
            "HeartbeatSeconds", "TimeoutSeconds",
            "Next", "End", "Catch", "Retry",
            "ResultPath", "InputPath", "OutputPath"
        ],

        "sdk": [
            "aws-cdk-lib", "aws-lambda-event-sources", "aws-dynamodb",
            "boto3", "botocore", "aws-sdk",
            "@aws-sdk/client-lambda",
            "@aws-sdk/client-s3",
            "@aws-sdk/client-sqs",
            "@aws-sdk/client-sns",
            "@aws-sdk/client-eventbridge",
            "@aws-sdk/client-dynamodb",
            "@aws-sdk/client-sfn",
            "Amazon.Lambda.Core",
            "Amazon.Lambda.APIGatewayEvents",
            "Amazon.Lambda.SQSEvents",
            "Amazon.Lambda.SNSEvents",
            "Amazon.Lambda.DynamoDBEvents"
        ],

        "configuration": [
            "serverless.yml", "serverless.yaml",
            "template.yaml", "template.yml",
            "samconfig.toml", "sam build",
            "AWS::Serverless::Function",
            "AWS::Serverless::StateMachine",
            "AWS::Lambda::Function",
            "AWS::Events::Rule",
            "AWS::SNS::Topic",
            "AWS::SQS::Queue",
            "AWS::DynamoDB::Table",
            "aws_lambda_function",
            "aws_sfn_state_machine",
            "aws_cloudwatch_event_rule",
            "aws_s3_bucket_notification",
            "provider: aws"
        ],

        "api_terms": [
            "Lambda.invoke", "InvokeFunction",
            "InvocationType", "RequestResponse",
            "Event", "DryRun",
            "Context", "aws_request_id",
            "function_name", "FunctionName"
        ]
    },


    # =========================================================
    # 2. MICROSOFT AZURE
    # =========================================================
    "AZURE": {
        "provider_names": [
            "Azure", "Microsoft Azure",
            "Azure Cloud"
        ],

        "faas": [
            "Azure Functions", "FunctionApp",
            "AzureFunction", "FunctionContext",
            "FunctionName", "FunctionBuilder",
            "func.FunctionApp", "azure.functions"
        ],

        "event_types": [
            "EventGridEvent", "CloudEvent",
            "ServiceBusReceivedMessage",
            "ServiceBusMessage", "EventData",
            "BlobCreatedEventData", "BlobDeletedEventData",
            "StorageQueueMessage", "TimerInfo",
            "DurableOrchestrationContext",
            "IDurableOrchestrationContext",
            "DurableTaskContext",
            "CosmosDBTrigger", "EventHubEvent",
            "EventHubMessage"
        ],

        "event_sources": [
            "Azure Event Grid", "Event Grid",
            "Azure Service Bus", "Service Bus",
            "Azure Event Hubs", "Event Hubs",
            "Azure Blob Storage", "Blob Storage",
            "Azure Queue Storage", "Queue Storage",
            "Azure Cosmos DB", "Cosmos DB",
            "Azure IoT Hub", "Azure Storage",
            "Azure API Management"
        ],

        "event_triggers": [
            "EventGridTrigger", "BlobTrigger",
            "QueueTrigger", "ServiceBusTrigger",
            "EventHubTrigger", "CosmosDBTrigger",
            "TimerTrigger", "HttpTrigger",
            "OrchestrationTrigger", "ActivityTrigger",
            "EntityTrigger", "DurableClient",
            "EventGridEventTrigger",
            "AzureWebJobsStorage",
            "Microsoft.EventGrid.EventSubscription",
            "Microsoft.Web/sites/functions"
        ],

        "messaging": [
            "ServiceBusClient", "ServiceBusSender",
            "ServiceBusReceiver", "ServiceBusProcessor",
            "EventGridPublisherClient",
            "EventGridEvent", "EventGridPublisher",
            "EventHubProducerClient",
            "EventHubConsumerClient",
            "BlobServiceClient", "QueueClient",
            "QueueServiceClient", "CosmosClient",
            "TopicClient", "SubscriptionClient",
            "ServiceBusTopic"
        ],

        "orchestration": [
            "Durable Functions", "DurableTask",
            "DurableOrchestrationContext",
            "IDurableOrchestrationContext",
            "TaskOrchestration",
            "OrchestrationTrigger",
            "ActivityTrigger", "EntityTrigger",
            "TaskHub", "DurableClient",
            "DurableTaskClient",
            "Microsoft.DurableTask",
            "Microsoft.Azure.WebJobs.Extensions.DurableTask",
            "Azure Logic Apps", "Logic Apps",
            "Microsoft.Logic/workflows",
            "WorkflowDefinition"
        ],

        "orchestration_terms": [
            "callActivity", "CallActivityAsync",
            "callSubOrchestrator",
            "CallSubOrchestratorAsync",
            "createTimer", "CreateTimer",
            "waitForExternalEvent",
            "WaitForExternalEvent",
            "continueAsNew", "ContinueAsNew",
            "DurableTaskClient",
            "ScheduleNewOrchestrationInstanceAsync",
            "RaiseEventAsync",
            "TerminateInstanceAsync",
            "OrchestrationContext",
            "TaskOrchestrationContext",
            "WorkflowTrigger"
        ],

        "sdk": [
            "azure-functions", "azure.functions",
            "azure-identity",
            "azure-servicebus",
            "azure-eventgrid",
            "azure-eventhub",
            "azure-storage-blob",
            "azure-storage-queue",
            "azure-cosmos",
            "Azure.Messaging.ServiceBus",
            "Azure.Messaging.EventGrid",
            "Azure.Messaging.EventHubs",
            "Azure.Storage.Blobs",
            "Azure.Storage.Queues",
            "Microsoft.Azure.Functions.Worker",
            "Microsoft.Azure.WebJobs"
        ],

        "configuration": [
            "host.json", "function.json",
            "local.settings.json",
            "azure.yaml", "bicep",
            "Microsoft.Web/sites",
            "Microsoft.Web/serverfarms",
            "Microsoft.EventGrid",
            "Microsoft.ServiceBus",
            "Microsoft.EventHub",
            "Microsoft.Storage",
            "Microsoft.Logic",
            "AzureWebJobsStorage",
            "FUNCTIONS_WORKER_RUNTIME",
            "functionTimeout",
            "extensions.durableTask"
        ],

        "api_terms": [
            "context.function_name",
            "context.invocation_id",
            "context.trace_context",
            "get_function_context",
            "HttpResponse",
            "HttpRequest",
            "FunctionContext",
            "CallActivityAsync",
            "StartNewAsync"
        ]
    },


    # =========================================================
    # 3. GOOGLE CLOUD PLATFORM (GCP)
    # =========================================================
    "GCP": {
        "provider_names": [
            "Google Cloud", "Google Cloud Platform",
            "GCP"
        ],

        "faas": [
            "Cloud Functions", "Cloud Run functions",
            "Cloud Run", "functions_framework",
            "Functions Framework", "google.cloud.functions",
            "CloudFunction"
        ],

        "event_types": [
            "CloudEvent", "CloudEventData",
            "StorageObjectData", "MessagePublishedData",
            "PubsubMessage", "PubsubMessagePublishedData",
            "AuditLog", "FirestoreEvent",
            "DocumentEventData", "FirebaseEvent",
            "Request", "Context",
            "CloudFunctionsEvent"
        ],

        "event_sources": [
            "Cloud Storage", "Google Cloud Storage",
            "Pub/Sub", "Cloud Pub/Sub",
            "Eventarc", "Firestore",
            "Firebase", "Cloud Audit Logs",
            "BigQuery", "Cloud Scheduler",
            "Cloud Tasks", "Cloud Logging",
            "Cloud Build", "Cloud SQL"
        ],

        "event_triggers": [
            "google.cloud.storage.object.v1.finalized",
            "google.cloud.storage.object.v1.deleted",
            "google.cloud.pubsub.topic.v1.messagePublished",
            "google.cloud.firestore.document.v1.created",
            "google.cloud.firestore.document.v1.updated",
            "google.cloud.firestore.document.v1.deleted",
            "onObjectFinalized", "onMessagePublished",
            "onDocumentCreated", "onDocumentUpdated",
            "onDocumentDeleted",
            "EventarcTrigger", "eventTrigger",
            "triggerRegion", "eventFilters",
            "google_eventarc_trigger",
            "google_cloudfunctions2_function"
        ],

        "messaging": [
            "PublisherClient", "SubscriberClient",
            "Publisher", "Subscriber",
            "Topic", "Subscription",
            "publish", "pull", "acknowledge",
            "Cloud Tasks", "CloudTasksClient",
            "Storage", "Blob",
            "FirestoreClient",
            "Eventarc"
        ],

        "orchestration": [
            "Google Cloud Workflows", "Workflows",
            "Workflow", "WorkflowExecution",
            "Execution", "Cloud Composer",
            "Cloud Tasks", "Workflows API",
            "google_workflows_workflow",
            "google_workflows_workflow_iam"
        ],

        "orchestration_terms": [
            "google.cloud.workflows",
            "executions.create",
            "executions.get",
            "executions.cancel",
            "workflow.yaml",
            "steps", "next",
            "switch", "parallel",
            "for", "try", "except",
            "raise", "call",
            "sys.get_env",
            "googleapis"
        ],

        "sdk": [
            "google-cloud-functions",
            "google-cloud-storage",
            "google-cloud-pubsub",
            "google-cloud-firestore",
            "google-cloud-tasks",
            "google-cloud-workflows",
            "google-cloud-eventarc",
            "google-cloud-logging",
            "google-cloud-scheduler",
            "functions-framework",
            "cloudevents",
            "google.cloud",
            "@google-cloud/functions-framework",
            "@google-cloud/storage",
            "@google-cloud/pubsub",
            "@google-cloud/workflows"
        ],

        "configuration": [
            "cloudbuild.yaml", "cloudbuild.yml",
            "app.yaml", "function.yaml",
            "main.py", "requirements.txt",
            "gcloud functions deploy",
            "gcloud run deploy",
            "gcloud eventarc triggers create",
            "google_cloudfunctions_function",
            "google_cloudfunctions2_function",
            "google_cloud_run_service",
            "google_cloud_run_v2_service",
            "google_eventarc_trigger",
            "google_pubsub_topic",
            "google_cloud_workflows_workflow",
            "google_storage_notification",
            "trigger_http", "entry_point",
            "event_trigger"
        ],

        "api_terms": [
            "functions_v1", "functions_v2",
            "CloudFunctionsServiceClient",
            "CloudFunctionServiceClient",
            "CloudEvent",
            "Request",
            "event_context",
            "google.auth",
            "run.googleapis.com",
            "cloudfunctions.googleapis.com"
        ]
    },


    # =========================================================
    # 4. IBM CLOUD
    # =========================================================
    "IBM_CLOUD": {
        "provider_names": [
            "IBM Cloud", "IBM", "IBM Cloud Pak"
        ],

        "faas": [
            "IBM Cloud Functions",
            "IBM Cloud Code Engine",
            "Code Engine", "CodeEngine",
            "ibmcloud ce",
            "OpenWhisk", "Apache OpenWhisk",
            "Whisk"
        ],

        "event_types": [
            "CloudEvent", "CloudEvents",
            "WhiskEvent", "Activation",
            "ActivationRecord", "TriggerEvent",
            "ActionInput", "ActionOutput",
            "CodeEngineJobRun"
        ],

        "event_sources": [
            "IBM Event Streams",
            "IBM Event Notifications",
            "IBM Cloud Object Storage",
            "IBM Cloudant",
            "IBM MQ",
            "Apache Kafka",
            "OpenWhisk Triggers",
            "OpenWhisk Rules",
            "Code Engine",
            "IBM Cloud Monitoring"
        ],

        "event_triggers": [
            "Trigger", "Rule",
            "EventNotifications",
            "CloudObjectStorageTrigger",
            "KafkaTrigger",
            "CloudantTrigger",
            "whisk trigger create",
            "whisk rule create",
            "ibmcloud fn trigger create",
            "ibmcloud ce subscription create",
            "CodeEngineSubscription"
        ],

        "messaging": [
            "Event Streams", "Kafka",
            "KafkaProducer", "KafkaConsumer",
            "EventNotifications",
            "Cloudant",
            "IBM MQ", "MQQueueManager",
            "COS", "CloudObjectStorage",
            "ObjectStorage"
        ],

        "orchestration": [
            "Apache OpenWhisk",
            "OpenWhisk Composer",
            "IBM Cloud Functions",
            "IBM Cloud Code Engine",
            "Code Engine Jobs",
            "Code Engine Applications"
        ],

        "orchestration_terms": [
            "sequence", "parallel",
            "if", "while", "try",
            "catch", "finally",
            "whisk.action", "whisk.trigger",
            "whisk.rule",
            "whisk package bind",
            "activationId",
            "activationNamespace",
            "blocking", "result"
        ],

        "sdk": [
            "ibm-cloud-sdk-core",
            "ibm-cloud-functions",
            "ibmcloud",
            "ibm_watson",
            "ibm-cos-sdk",
            "ibm-cos-sdk-python",
            "ibmcloud-python-sdk",
            "openwhisk",
            "wsk",
            "kafka-python",
            "confluent-kafka"
        ],

        "configuration": [
            "manifest.yaml",
            "manifest.yml",
            "project.yaml",
            "deploy.yaml",
            "docker-compose.yml",
            "ibmcloud ce",
            "ibmcloud fn",
            "ibmcloud target",
            "ibmcloud fn action create",
            "ibmcloud fn trigger create",
            "ibmcloud fn rule create",
            "ibmcloud ce application create",
            "ibmcloud ce job create",
            "ibmcloud ce subscription create",
            "openwhisk.yml",
            "serverless.yml",
            "ibm_cloud_code_engine"
        ],

        "api_terms": [
            "activationId", "activation",
            "invoke", "invokeAction",
            "trigger", "fire",
            "blocking", "result",
            "whisk.auth", "whisk.host",
            "OPENWHISK_APIHOST",
            "OPENWHISK_AUTH"
        ]
    },


    # =========================================================
    # 5. ORACLE CLOUD INFRASTRUCTURE (OCI)
    # =========================================================
    "ORACLE_CLOUD": {
        "provider_names": [
            "Oracle Cloud", "Oracle Cloud Infrastructure",
            "OCI"
        ],

        "faas": [
            "Oracle Functions", "OCI Functions",
            "Fn Project", "Fn Serverless",
            "fn deploy", "fn invoke",
            "FunctionsApplication"
        ],

        "event_types": [
            "CloudEvent", "CloudEvents",
            "OCIEvent", "EventsEnvelope",
            "ObjectStorageEvent",
            "StreamingMessage",
            "QueueMessage",
            "NotificationMessage",
            "FunctionsInvokeRequest"
        ],

        "event_sources": [
            "OCI Events", "Oracle Events Service",
            "Object Storage", "OCI Object Storage",
            "OCI Streaming", "Oracle Streaming",
            "OCI Notifications",
            "OCI Queue",
            "OCI API Gateway",
            "Service Connector Hub",
            "OCI Connector Hub",
            "Autonomous Database"
        ],

        "event_triggers": [
            "com.oraclecloud.objectstorage",
            "com.oraclecloud.functions",
            "com.oraclecloud.streaming",
            "ObjectCreate", "ObjectDelete",
            "CreateObject", "DeleteObject",
            "EventRule", "EventType",
            "oci_events_rule",
            "oci_functions_function",
            "oci_functions_application",
            "oci_streaming_stream"
        ],

        "messaging": [
            "OCI Streaming", "StreamClient",
            "PutMessages", "GetMessages",
            "OCI Queue", "QueueClient",
            "OCI Notifications",
            "NotificationClient",
            "ServiceConnector",
            "ObjectStorageClient",
            "PublishMessage", "PublishMessages"
        ],

        "orchestration": [
            "OCI Process Automation",
            "Oracle Integration Cloud",
            "Oracle Integration",
            "OCI Events",
            "Service Connector Hub",
            "OCI Resource Manager"
        ],

        "orchestration_terms": [
            "Workflow", "IntegrationInstance",
            "IntegrationFlow",
            "IntegrationEndpoint",
            "ProcessAutomation",
            "ServiceConnector",
            "CreateIntegrationInstance",
            "ExecuteIntegration",
            "IntegrationTrigger"
        ],

        "sdk": [
            "oci", "oci-python-sdk",
            "oci-java-sdk",
            "oci-go-sdk",
            "oci-cli",
            "fnproject",
            "fn",
            "oracle-functions",
            "oracle-cloud-sdk",
            "oci-functions"
        ],

        "configuration": [
            "func.yaml", "func.yml",
            "func.json",
            "oci.yaml", "oci.yml",
            "terraform.tf", "main.tf",
            "oci_functions_function",
            "oci_functions_application",
            "oci_events_rule",
            "oci_streaming_stream",
            "oci_queue_queue",
            "oci_objectstorage_bucket",
            "oci_apigateway_gateway",
            "oracle-functions",
            "oraclecloud.com",
            "OCIR"
        ],

        "api_terms": [
            "InvokeFunction", "invoke",
            "FunctionClient",
            "FunctionsInvokeClient",
            "FunctionId", "ApplicationId",
            "fn invoke",
            "oci functions function invoke",
            "opc-request-id"
        ]
    },


    # =========================================================
    # 6. ALIBABA CLOUD
    # =========================================================
    "ALIBABA_CLOUD": {
        "provider_names": [
            "Alibaba Cloud", "Alibaba",
            "Aliyun"
        ],

        "faas": [
            "Function Compute", "FC",
            "FC Function", "FC3",
            "Aliyun Function Compute",
            "aliyun_fc"
        ],

        "event_types": [
            "CloudEvents", "CloudEvent",
            "FCEvent", "InvocationEvent",
            "OSSObjectEvent",
            "MNSMessage",
            "RocketMQMessage",
            "TableStoreEvent",
            "SLSLogEvent",
            "HTTPTriggerEvent",
            "TimerEvent"
        ],

        "event_sources": [
            "Alibaba Cloud EventBridge",
            "EventBridge",
            "Object Storage Service", "OSS",
            "Message Service", "MNS",
            "RocketMQ",
            "ApsaraMQ",
            "Table Store", "Tablestore",
            "Log Service", "SLS",
            "API Gateway",
            "Cloud Monitor",
            "Cloud Scheduler"
        ],

        "event_triggers": [
            "OSS Trigger", "MNS Trigger",
            "Timer Trigger", "HTTP Trigger",
            "Tablestore Trigger",
            "EventBridge Trigger",
            "RocketMQ Trigger",
            "Log Service Trigger",
            "oss:ObjectCreated:*",
            "oss:ObjectRemoved:*",
            "Aliyun::Serverless::Function",
            "Aliyun::Serverless::Service",
            "serviceName", "functionName",
            "triggerConfig", "triggerType"
        ],

        "messaging": [
            "EventBridge", "EventBus",
            "PutEvents", "PutEvent",
            "MNSClient", "MNS",
            "RocketMQClient",
            "Producer", "Consumer",
            "ApsaraMQ",
            "TablestoreClient",
            "LogClient", "SLS"
        ],

        "orchestration": [
            "Serverless Workflow",
            "Alibaba Cloud Serverless Workflow",
            "EventBridge",
            "Function Compute Workflow",
            "Workflow",
            "ServerlessWorkflow"
        ],

        "orchestration_terms": [
            "StartExecution", "GetExecution",
            "StopExecution", "Execution",
            "WorkflowName", "WorkflowId",
            "FlowName", "Task",
            "Parallel", "Choice",
            "Retry", "Catch",
            "Next", "End",
            "wait", "foreach",
            "aliyun_serverless_workflow_flow"
        ],

        "sdk": [
            "aliyun-python-sdk",
            "alibabacloud_fc",
            "alibabacloud_fc20230330",
            "alibabacloud_eventbridge",
            "alibabacloud_tea",
            "aliyun-java-sdk",
            "aliyun-sdk",
            "aliyun-oss-python-sdk",
            "oss2",
            "alibabacloud_mns",
            "alibabacloud_sls"
        ],

        "configuration": [
            "template.yml", "template.yaml",
            "s.yaml", "s.yml",
            "serverless.yml",
            "serverless.yaml",
            "fun.yml", "fun.yaml",
            "s.yaml",
            "aliyun_fc_function",
            "alicloud_fc_function",
            "alicloud_event_bridge",
            "Aliyun::Serverless::Service",
            "Aliyun::Serverless::Function",
            "aliyun.com",
            "ROSTemplateFormatVersion",
            "triggers"
        ],

        "api_terms": [
            "InvokeFunction", "GetFunction",
            "CreateFunction", "UpdateFunction",
            "StartExecution",
            "X-Fc-Invocation-Type",
            "X-Fc-Request-Id",
            "X-Fc-Account-Id",
            "serviceName", "functionName"
        ]
    },


    # =========================================================
    # 7. TENCENT CLOUD
    # =========================================================
    "TENCENT_CLOUD": {
        "provider_names": [
            "Tencent Cloud", "Tencent",
            "Tencent Serverless"
        ],

        "faas": [
            "Serverless Cloud Function",
            "SCF", "Tencent SCF",
            "Cloud Function",
            "scf",
            "TENCENTCLOUD_SCF"
        ],

        "event_types": [
            "SCFEvent", "CloudEvent",
            "COSObjectEvent",
            "CMQMessage",
            "CKafkaMessage",
            "CLSLogEvent",
            "TimerEvent",
            "APIGatewayEvent",
            "CynosDBEvent",
            "TDMQMessage"
        ],

        "event_sources": [
            "Cloud Object Storage", "COS",
            "Tencent EventBridge",
            "CMQ", "TDMQ",
            "CKafka",
            "Cloud Log Service", "CLS",
            "API Gateway",
            "Tencent Cloud Monitor",
            "Tencent Cloud Database",
            "Tencent Cloud Scheduler"
        ],

        "event_triggers": [
            "COS Trigger", "Timer Trigger",
            "CMQ Trigger", "CKafka Trigger",
            "CLS Trigger", "API Gateway Trigger",
            "EventBridge Trigger",
            "CosEvent",
            "cos:ObjectCreated:*",
            "cos:ObjectRemoved:*",
            "SCF Trigger",
            "TriggerConfig",
            "TriggerName",
            "Enable", "Qualifier"
        ],

        "messaging": [
            "EventBridge", "EventBus",
            "CMQ", "CMQClient",
            "TDMQ", "CKafka",
            "KafkaProducer", "KafkaConsumer",
            "COSClient", "CLSClient",
            "PublishMessage", "SendMessage",
            "ReceiveMessage"
        ],

        "orchestration": [
            "Tencent Cloud Workflow",
            "Tencent Cloud Workflows",
            "Cloud Workflow",
            "SCF Workflow",
            "EventBridge"
        ],

        "orchestration_terms": [
            "Workflow", "WorkflowId",
            "WorkflowName", "Execution",
            "StartExecution", "DescribeExecution",
            "StopExecution", "Task",
            "Choice", "Parallel",
            "Retry", "Catch",
            "Next", "End",
            "FlowDefinition"
        ],

        "sdk": [
            "tencentcloud-sdk-python",
            "tencentcloud-sdk-nodejs",
            "tencentcloud-sdk-java",
            "tencentcloud-sdk-go",
            "tencentcloud-sdk-php",
            "tencentcloud.scf",
            "cos-python-sdk-v5",
            "qcloud_cos",
            "tccli",
            "tencentcloud"
        ],

        "configuration": [
            "serverless.yml", "serverless.yaml",
            "template.yaml", "template.yml",
            "scf.yaml", "scf.yml",
            "sls.yml", "sls.yaml",
            "tencentcloud_scf_function",
            "tencentcloud_cos_bucket",
            "tencentcloud_eventbridge_bus",
            "TENCENTCLOUD_SECRET_ID",
            "TENCENTCLOUD_SECRET_KEY",
            "Runtime", "Handler",
            "Triggers", "Namespace",
            "Region", "MemorySize"
        ],

        "api_terms": [
            "Invoke", "InvokeFunction",
            "InvokeRequest", "InvokeResponse",
            "GetFunction", "CreateFunction",
            "UpdateFunction", "DeleteFunction",
            "RequestId", "FunctionName",
            "Namespace", "Qualifier"
        ]
    },


    # =========================================================
    # 8. HUAWEI CLOUD
    # =========================================================
    "HUAWEI_CLOUD": {
        "provider_names": [
            "Huawei Cloud", "Huawei",
            "HUAWEI CLOUD"
        ],

        "faas": [
            "FunctionGraph", "Function Graph",
            "Huawei FunctionGraph",
            "FG Function", "FunctionGraph Function"
        ],

        "event_types": [
            "FunctionGraphEvent", "CloudEvent",
            "OBSObjectEvent",
            "SMNMessage",
            "DISRecord",
            "DMSMessage",
            "APIGatewayEvent",
            "TimerEvent",
            "LTSLogEvent",
            "KafkaMessage"
        ],

        "event_sources": [
            "Object Storage Service", "OBS",
            "Simple Message Notification", "SMN",
            "Data Ingestion Service", "DIS",
            "Distributed Message Service", "DMS",
            "EventGrid", "Event Grid",
            "API Gateway",
            "Log Tank Service", "LTS",
            "Distributed Cache Service",
            "Kafka",
            "Cloud Eye"
        ],

        "event_triggers": [
            "OBS Trigger", "SMN Trigger",
            "DIS Trigger", "DMS Trigger",
            "Timer Trigger", "APIG Trigger",
            "LTS Trigger", "Kafka Trigger",
            "ObjectCreated", "ObjectRemoved",
            "OBS:ObjectCreated:*",
            "OBS:ObjectRemoved:*",
            "FunctionGraphTrigger",
            "TriggerConfig",
            "trigger_type",
            "trigger_type_code"
        ],

        "messaging": [
            "SMN", "SMNClient",
            "DMS", "DMSClient",
            "DIS", "DISClient",
            "Kafka", "KafkaProducer",
            "KafkaConsumer",
            "EventGrid", "EventBus",
            "PublishMessage", "SendMessage",
            "ConsumeMessage"
        ],

        "orchestration": [
            "FunctionGraph Workflow",
            "FunctionGraph Workflow Service",
            "FunctionGraph",
            "Huawei Cloud Workflow",
            "EventGrid"
        ],

        "orchestration_terms": [
            "Workflow", "WorkflowId",
            "WorkflowName", "Execution",
            "StartExecution", "StopExecution",
            "Task", "Choice", "Parallel",
            "Retry", "Catch",
            "Next", "End",
            "FlowDefinition"
        ],

        "sdk": [
            "huaweicloudsdkcore",
            "huaweicloudsdkfunctiongraph",
            "huaweicloudsdkobs",
            "huaweicloudsdksmn",
            "huaweicloudsdkdis",
            "huaweicloudsdkdms",
            "huaweicloudsdkeventgrid",
            "huaweicloudsdkapig",
            "huaweicloud-sdk-python",
            "huaweicloud-sdk-java",
            "huaweicloud-sdk-go",
            "huaweicloudsdk"
        ],

        "configuration": [
            "serverless.yml", "serverless.yaml",
            "template.yaml", "template.yml",
            "functiongraph.yaml",
            "functiongraph.yml",
            "huaweicloud_functiongraph_function",
            "huaweicloud_obs_bucket",
            "huaweicloud_smn_topic",
            "huaweicloud_apig_api",
            "huaweicloud_eventgrid",
            "Runtime", "Handler",
            "FuncCode", "FuncName",
            "FuncVersion", "FuncUrn",
            "TriggerConfig",
            "FunctionGraph"
        ],

        "api_terms": [
            "InvokeFunction",
            "CreateFunction",
            "UpdateFunction",
            "DeleteFunction",
            "FunctionUrn", "FuncUrn",
            "FunctionName",
            "X-Auth-Token",
            "X-Project-Id"
        ]
    },


    # =========================================================
    # 9. CLOUDFLARE
    # =========================================================
    "CLOUDFLARE": {
        "provider_names": [
            "Cloudflare", "Cloudflare Workers"
        ],

        "faas": [
            "Cloudflare Workers", "Worker",
            "WorkerEntrypoint",
            "WorkerEntrypoint", "DurableObject",
            "cloudflare:workers",
            "workerd", "wrangler"
        ],

        "event_types": [
            "FetchEvent", "ScheduledEvent",
            "ExecutionContext",
            "MessageEvent", "MessageBatch",
            "QueueMessage",
            "EmailMessage",
            "TailEvent",
            "DurableObjectState",
            "DurableObjectNamespace",
            "Request", "Response"
        ],

        "event_sources": [
            "Workers Routes", "Workers",
            "Cron Triggers", "Queues",
            "Cloudflare Queues",
            "Durable Objects",
            "R2 Object Storage",
            "D1 Database",
            "Workers KV",
            "Email Workers",
            "Tail Workers",
            "Cloudflare Workflows",
            "Cloudflare Pub/Sub"
        ],

        "event_triggers": [
            "fetch", "scheduled",
            "queue", "email",
            "tail", "alarm",
            "webSocketMessage",
            "webSocketClose",
            "webSocketError",
            "QueueEvent", "CronTrigger",
            "scheduledHandler",
            "queueHandler",
            "EmailEvent",
            "DurableObjectAlarm",
            "wrangler.toml",
            "wrangler.jsonc",
            "triggers.crons",
            "queues.producers",
            "queues.consumers"
        ],

        "messaging": [
            "Queue", "QueueProducer",
            "QueueConsumer", "MessageBatch",
            "Message", "send",
            "sendBatch", "ack",
            "retry",
            "DurableObjectNamespace",
            "DurableObjectStorage",
            "WebSocketPair"
        ],

        "orchestration": [
            "Cloudflare Workflows",
            "Workflow", "WorkflowEntrypoint",
            "WorkflowStep",
            "Durable Objects",
            "DurableObject"
        ],

        "orchestration_terms": [
            "WorkflowEntrypoint",
            "WorkflowStep",
            "step.do",
            "step.sleep",
            "step.sleepUntil",
            "step.waitForEvent",
            "step.waitForEvent",
            "WorkflowEvent",
            "WorkflowInstance",
            "createBatch",
            "DurableObject",
            "blockConcurrencyWhile",
            "waitUntil",
            "ctx.waitUntil"
        ],

        "sdk": [
            "wrangler", "cloudflare",
            "@cloudflare/workers-types",
            "@cloudflare/workers-shared",
            "cloudflare-workers",
            "miniflare",
            "workerd",
            "cloudflare",
            "cloudflare-api"
        ],

        "configuration": [
            "wrangler.toml",
            "wrangler.json",
            "wrangler.jsonc",
            "wrangler.yaml",
            "wrangler.yml",
            "wrangler deploy",
            "wrangler dev",
            "wrangler publish",
            "main =",
            "compatibility_date",
            "compatibility_flags",
            "durable_objects",
            "migrations",
            "queues",
            "r2_buckets",
            "d1_databases",
            "kv_namespaces",
            "services",
            "triggers",
            "cloudflare_worker"
        ],

        "api_terms": [
            "fetch(request, env, ctx)",
            "export default",
            "scheduled(controller, env, ctx)",
            "queue(batch, env, ctx)",
            "ctx.waitUntil",
            "env.MY_QUEUE.send",
            "env.MY_WORKFLOW.create",
            "env.MY_DURABLE_OBJECT"
        ]
    },


    # =========================================================
    # 10. DIGITALOCEAN
    # =========================================================
    "DIGITALOCEAN": {
        "provider_names": [
            "DigitalOcean", "Digital Ocean",
            "DO Cloud"
        ],

        "faas": [
            "DigitalOcean Functions",
            "DigitalOcean Serverless",
            "doctl serverless",
            "do-functions",
            "functions-framework"
        ],

        "event_types": [
            "DigitalOceanEvent",
            "CloudEvent",
            "HTTPEvent",
            "ScheduledEvent",
            "FunctionEvent",
            "Request",
            "Response"
        ],

        "event_sources": [
            "DigitalOcean Functions",
            "DigitalOcean App Platform",
            "Spaces",
            "Spaces Object Storage",
            "App Platform",
            "HTTP",
            "Scheduled Functions"
        ],

        "event_triggers": [
            "HTTP Trigger",
            "Scheduled Trigger",
            "Cron Trigger",
            "Functions Trigger",
            "http",
            "schedule",
            "cron",
            "routes",
            "source_dir",
            "entry_point"
        ],

        "messaging": [
            "DigitalOcean Spaces",
            "SpacesClient",
            "S3Client",
            "Kafka",
            "Redis",
            "Managed Databases",
            "publish",
            "send",
            "receive"
        ],

        "orchestration": [
            "DigitalOcean App Platform",
            "DigitalOcean Functions",
            "App Platform",
            "App Spec",
            "Scheduled Functions"
        ],

        "orchestration_terms": [
            "jobs", "workers",
            "services", "functions",
            "routes", "components",
            "deploy",
            "schedule",
            "cron",
            "run_command",
            "build_command"
        ],

        "sdk": [
            "digitalocean",
            "python-digitalocean",
            "doctl",
            "godo",
            "digitalocean-go",
            "DigitalOcean API",
            "boto3",
            "aws-sdk"
        ],

        "configuration": [
            "project.yml",
            "project.yaml",
            "serverless.yml",
            "serverless.yaml",
            "function.yml",
            "function.yaml",
            "app.yaml",
            "app.yml",
            "doctl",
            "doctl serverless",
            "doctl apps",
            "digitalocean_app",
            "digitalocean_spaces_bucket",
            "digitalocean_functions",
            "runtime",
            "memory",
            "timeout"
        ],

        "api_terms": [
            "Functions API",
            "Apps API",
            "CreateFunction",
            "InvokeFunction",
            "GetFunction",
            "Deploy",
            "CreateApp",
            "UpdateApp",
            "doctl serverless deploy",
            "doctl serverless invoke"
        ]
    }

}
