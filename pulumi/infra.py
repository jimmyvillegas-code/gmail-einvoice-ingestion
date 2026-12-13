"""AWS infrastructure for the Gmail electronic invoice processor (Pulumi + Python)."""
import json
import os

import pulumi
import pulumi_aws as aws
import pulumi_docker_build as docker_build

config = pulumi.Config()
stack = pulumi.get_stack()
prefix = config.get("prefix") or "gmail-invoices"
name = f"{prefix}-{stack}"
mailbox_id = config.get("mailboxId") or "invoices"
gmail_query = config.get("gmailQuery") or "has:attachment (filename:zip OR filename:xml)"
lookback_days = config.get_int("initialLookbackDays") or 7
schedule_enabled = config.get_bool("scheduleEnabled") or False
schedule_rate = config.get("scheduleRate") or "rate(5 minutes)"
alert_email = config.get("alertEmail")
lab_role_arn = config.get("labRoleArn")
collector_concurrency = config.get_int("collectorReservedConcurrency") or 0
docker_builder = config.get("dockerBuilder") or "desktop-linux"
app_dir = config.get("appDir") or os.path.join(os.path.dirname(__file__), "..", "app")

account_id = aws.get_caller_identity_output().account_id
tags = {"Project": prefix, "Stack": stack, "ManagedBy": "Pulumi"}

bucket = aws.s3.Bucket("bucket", bucket_prefix=f"{name}-", force_destroy=True, tags=tags)

aws.s3.BucketPublicAccessBlock(
    "bucket-public-access",
    bucket=bucket.id,
    block_public_acls=True,
    block_public_policy=True,
    ignore_public_acls=True,
    restrict_public_buckets=True,
)

aws.s3.BucketServerSideEncryptionConfiguration(
    "bucket-encryption",
    bucket=bucket.id,
    rules=[{"apply_server_side_encryption_by_default": {"sse_algorithm": "AES256"}}],
)

aws.s3.BucketVersioning(
    "bucket-versioning",
    bucket=bucket.id,
    versioning_configuration=aws.s3.BucketVersioningVersioningConfigurationArgs(status="Enabled"),
)

dlq = aws.sqs.Queue("dlq", name=f"{name}-dlq", message_retention_seconds=14 * 86_400, tags=tags)

queue = aws.sqs.Queue(
    "queue",
    name=f"{name}-events",
    visibility_timeout_seconds=1_800,
    message_retention_seconds=4 * 86_400,
    redrive_policy=dlq.arn.apply(lambda arn: json.dumps({"deadLetterTargetArn": arn, "maxReceiveCount": 5})),
    tags=tags,
)

queue_policy = aws.sqs.QueuePolicy(
    "queue-policy",
    queue_url=queue.id,
    policy=pulumi.Output.all(queue.arn, bucket.arn, account_id).apply(
        lambda a: json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "AllowS3Events",
                        "Effect": "Allow",
                        "Principal": {"Service": "s3.amazonaws.com"},
                        "Action": "sqs:SendMessage",
                        "Resource": a[0],
                        "Condition": {
                            "ArnEquals": {"aws:SourceArn": a[1]},
                            "StringEquals": {"aws:SourceAccount": a[2]},
                        },
                    }
                ],
            }
        )
    ),
)

aws.s3.BucketNotification(
    "bucket-notification",
    bucket=bucket.id,
    queues=[
        aws.s3.BucketNotificationQueueArgs(queue_arn=queue.arn, events=["s3:ObjectCreated:*"], filter_prefix="emails/")
    ],
    opts=pulumi.ResourceOptions(depends_on=[queue_policy]),
)

table = aws.dynamodb.Table(
    "table",
    name=f"{name}-documents",
    billing_mode="PAY_PER_REQUEST",
    hash_key="pk",
    attributes=[aws.dynamodb.TableAttributeArgs(name="pk", type="S")],
    point_in_time_recovery=aws.dynamodb.TablePointInTimeRecoveryArgs(enabled=True),
    tags=tags,
)

gmail_secret = aws.secretsmanager.Secret(
    "gmail-secret",
    name=f"{name}/gmail-oauth",
    recovery_window_in_days=0,
    description="Gmail OAuth 2.0 credentials (read-only)",
    tags=tags,
)

repo = aws.ecr.Repository(
    "repo",
    name=name,
    force_delete=True,
    image_tag_mutability="MUTABLE",
    image_scanning_configuration=aws.ecr.RepositoryImageScanningConfigurationArgs(scan_on_push=True),
    tags=tags,
)

aws.ecr.LifecyclePolicy(
    "repo-lifecycle",
    repository=repo.name,
    policy=json.dumps(
        {
            "rules": [
                {
                    "rulePriority": 1,
                    "description": "Keep the 5 most recent images",
                    "selection": {"tagStatus": "any", "countType": "imageCountMoreThan", "countNumber": 5},
                    "action": {"type": "expire"},
                }
            ]
        }
    ),
)

auth = aws.ecr.get_authorization_token_output(registry_id=repo.registry_id)

image = docker_build.Image(
    "image",
    context=docker_build.BuildContextArgs(location=app_dir),
    platforms=[docker_build.Platform.LINUX_AMD64],
    exec_=True,
    builder=docker_build.BuilderConfigArgs(name=docker_builder),
    push=True,
    tags=[repo.repository_url.apply(lambda url: f"{url}:latest")],
    registries=[
        docker_build.RegistryArgs(address=repo.repository_url, username=auth.user_name, password=auth.password)
    ],
)

image_uri = pulumi.Output.concat(repo.repository_url, "@", image.digest)


def lambda_role(role_name: str, statements) -> pulumi.Output:
    if lab_role_arn:
        return pulumi.Output.from_input(lab_role_arn)
    role = aws.iam.Role(
        role_name,
        name=f"{name}-{role_name}",
        assume_role_policy=json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}
                ],
            }
        ),
        tags=tags,
    )
    aws.iam.RolePolicyAttachment(
        f"{role_name}-logs",
        role=role.name,
        policy_arn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
    )
    aws.iam.RolePolicy(
        f"{role_name}-policy",
        role=role.id,
        policy=statements.apply(lambda s: json.dumps({"Version": "2012-10-17", "Statement": s})),
    )
    return role.arn


collector_role_arn = lambda_role(
    "collector-role",
    pulumi.Output.all(bucket.arn, table.arn, gmail_secret.arn).apply(
        lambda a: [
            {"Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"], "Resource": f"{a[0]}/emails/*"},
            {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": a[0]},
            {"Effect": "Allow", "Action": ["dynamodb:GetItem", "dynamodb:PutItem"], "Resource": a[1]},
            {"Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": a[2]},
        ]
    ),
)

processor_role_arn = lambda_role(
    "processor-role",
    pulumi.Output.all(bucket.arn, table.arn, queue.arn).apply(
        lambda a: [
            {"Effect": "Allow", "Action": "s3:GetObject", "Resource": f"{a[0]}/emails/*"},
            {
                "Effect": "Allow",
                "Action": "s3:PutObject",
                "Resource": [f"{a[0]}/xml/*", f"{a[0]}/attachments/*", f"{a[0]}/rejected/*"],
            },
            {"Effect": "Allow", "Action": ["dynamodb:GetItem", "dynamodb:PutItem"], "Resource": a[1]},
            {
                "Effect": "Allow",
                "Action": [
                    "sqs:ReceiveMessage",
                    "sqs:DeleteMessage",
                    "sqs:GetQueueAttributes",
                    "sqs:ChangeMessageVisibility",
                ],
                "Resource": a[2],
            },
        ]
    ),
)

common_env = {"BUCKET_NAME": bucket.bucket, "TABLE_NAME": table.name}


def lambda_function(fn: str, role_arn, memory: int, timeout: int, command=None, env=None, reserved=None):
    fn_name = f"{name}-{fn}"
    logs = aws.cloudwatch.LogGroup(f"{fn}-logs", name=f"/aws/lambda/{fn_name}", retention_in_days=30, tags=tags)
    return aws.lambda_.Function(
        fn,
        name=fn_name,
        package_type="Image",
        image_uri=image_uri,
        role=role_arn,
        architectures=["x86_64"],
        memory_size=memory,
        timeout=timeout,
        image_config=aws.lambda_.FunctionImageConfigArgs(commands=command) if command else None,
        environment=aws.lambda_.FunctionEnvironmentArgs(variables={**common_env, **(env or {})}),
        reserved_concurrent_executions=reserved if reserved and reserved > 0 else None,
        tags=tags,
        opts=pulumi.ResourceOptions(depends_on=[logs]),
    )


collector = lambda_function(
    "collector",
    collector_role_arn,
    memory=512,
    timeout=120,
    reserved=collector_concurrency,
    env={
        "MAILBOX_ID": mailbox_id,
        "GMAIL_SECRET_ID": gmail_secret.name,
        "GMAIL_QUERY": gmail_query,
        "INITIAL_LOOKBACK_DAYS": str(lookback_days),
    },
)

processor = lambda_function("processor", processor_role_arn, memory=2_048, timeout=300, command=["processor.handler"])

aws.lambda_.EventSourceMapping(
    "processor-sqs",
    event_source_arn=queue.arn,
    function_name=processor.arn,
    batch_size=1,
    function_response_types=["ReportBatchItemFailures"],
    scaling_config=aws.lambda_.EventSourceMappingScalingConfigArgs(maximum_concurrency=5),
)

if lab_role_arn:
    scheduler_role_arn = pulumi.Output.from_input(lab_role_arn)
else:
    scheduler_role = aws.iam.Role(
        "scheduler-role",
        name=f"{name}-scheduler-role",
        assume_role_policy=account_id.apply(
            lambda acct: json.dumps(
                {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"Service": "scheduler.amazonaws.com"},
                            "Action": "sts:AssumeRole",
                            "Condition": {"StringEquals": {"aws:SourceAccount": acct}},
                        }
                    ],
                }
            )
        ),
        tags=tags,
    )
    aws.iam.RolePolicy(
        "scheduler-policy",
        role=scheduler_role.id,
        policy=collector.arn.apply(
            lambda arn: json.dumps(
                {
                    "Version": "2012-10-17",
                    "Statement": [{"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": arn}],
                }
            )
        ),
    )
    scheduler_role_arn = scheduler_role.arn

aws.scheduler.Schedule(
    "collector-schedule",
    name=f"{name}-collector",
    schedule_expression=schedule_rate,
    schedule_expression_timezone="America/Bogota",
    state="ENABLED" if schedule_enabled else "DISABLED",
    flexible_time_window=aws.scheduler.ScheduleFlexibleTimeWindowArgs(mode="OFF"),
    target=aws.scheduler.ScheduleTargetArgs(
        arn=collector.arn,
        role_arn=scheduler_role_arn,
        retry_policy=aws.scheduler.ScheduleTargetRetryPolicyArgs(maximum_retry_attempts=2),
    ),
)

alerts = aws.sns.Topic("alerts", name=f"{name}-alerts", tags=tags)
if alert_email:
    aws.sns.TopicSubscription("alerts-email", topic=alerts.arn, protocol="email", endpoint=alert_email)


def alarm(
    alarm_name: str,
    namespace: str,
    metric: str,
    dimensions: dict,
    threshold: float,
    stat="Sum",
    period=300,
    description="",
):
    return aws.cloudwatch.MetricAlarm(
        alarm_name,
        name=f"{name}-{alarm_name}",
        namespace=namespace,
        metric_name=metric,
        dimensions=dimensions,
        statistic=stat,
        period=period,
        evaluation_periods=1,
        threshold=threshold,
        comparison_operator="GreaterThanOrEqualToThreshold",
        treat_missing_data="notBreaching",
        alarm_description=description,
        alarm_actions=[alerts.arn],
        ok_actions=[alerts.arn],
        tags=tags,
    )


alarm(
    "collector-errors",
    "AWS/Lambda",
    "Errors",
    {"FunctionName": collector.name},
    1,
    description="Collector errors (for example, an invalid OAuth token)",
)
alarm(
    "processor-errors",
    "AWS/Lambda",
    "Errors",
    {"FunctionName": processor.name},
    1,
    description="Unhandled processor errors",
)
alarm(
    "dlq-messages",
    "AWS/SQS",
    "ApproximateNumberOfMessagesVisible",
    {"QueueName": dlq.name},
    1,
    stat="Maximum",
    description="Messages in the DLQ need review",
)
alarm(
    "queue-age",
    "AWS/SQS",
    "ApproximateAgeOfOldestMessage",
    {"QueueName": queue.name},
    900,
    stat="Maximum",
    description="The oldest message has waited more than 15 minutes",
)

pulumi.export("bucket_name", bucket.bucket)
pulumi.export("queue_url", queue.url)
pulumi.export("dlq_url", dlq.url)
pulumi.export("table_name", table.name)
pulumi.export("gmail_secret_name", gmail_secret.name)
pulumi.export("ecr_repository_url", repo.repository_url)
pulumi.export("image_uri", image_uri)
pulumi.export("collector_function", collector.name)
pulumi.export("processor_function", processor.name)
pulumi.export("alerts_topic_arn", alerts.arn)
