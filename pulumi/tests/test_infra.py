"""Infrastructure unit tests with Pulumi mocks (no AWS account required)."""
import json
import os
import sys

import pulumi

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

created = {}


class Mocks(pulumi.runtime.Mocks):
    def new_resource(self, args: pulumi.runtime.MockResourceArgs):
        outputs = dict(args.inputs)
        rid = f"{args.name}-id"
        outputs.setdefault("arn", f"arn:aws:mock:us-east-1:123456789012:{args.name}")
        if args.typ == "aws:sqs/queue:Queue":
            outputs["url"] = f"https://sqs.us-east-1.amazonaws.com/123456789012/{args.inputs.get('name')}"
            rid = outputs["url"]
        if args.typ == "aws:s3/bucket:Bucket":
            outputs["bucket"] = "gmail-invoices-dev-abc"
        if args.typ == "aws:ecr/repository:Repository":
            outputs["repositoryUrl"] = "123456789012.dkr.ecr.us-east-1.amazonaws.com/gmail-invoices-dev"
            outputs["registryId"] = "123456789012"
        if args.typ == "docker-build:index:Image":
            outputs["digest"] = "sha256:abc"
        created[args.name] = (args.typ, outputs)
        return [rid, outputs]

    def call(self, args: pulumi.runtime.MockCallArgs):
        if args.token == "aws:index/getCallerIdentity:getCallerIdentity":
            return {"accountId": "123456789012", "arn": "arn", "userId": "u", "id": "123456789012"}
        if args.token == "aws:ecr/getAuthorizationToken:getAuthorizationToken":
            return {
                "userName": "AWS",
                "password": "mock-password",  # pragma: allowlist secret
                "proxyEndpoint": "x",
                "authorizationToken": "t",
            }
        return {}


pulumi.runtime.set_mocks(Mocks(), project="gmail-invoices", stack="dev", preview=False)

import infra  # noqa: E402


def _get(name):
    return created[name][1]


@pulumi.runtime.test
def test_lambdas_use_docker_image_by_digest():
    def check(args):
        uri = args[0]
        assert uri.endswith("@sha256:abc")
        collector, processor = _get("collector"), _get("processor")
        assert collector["packageType"] == "Image" and processor["packageType"] == "Image"
        assert processor["imageConfig"]["commands"] == ["processor.handler"]
        assert collector["timeout"] == 120 and processor["timeout"] == 300
        assert "reservedConcurrentExecutions" not in collector

    return pulumi.Output.all(infra.image_uri, infra.collector.arn, infra.processor.arn).apply(check)


@pulumi.runtime.test
def test_queue_with_dlq_and_visibility():
    def check(_):
        queue = _get("queue")
        assert queue["visibilityTimeoutSeconds"] == 1_800
        assert json.loads(queue["redrivePolicy"])["maxReceiveCount"] == 5
        assert _get("dlq")["messageRetentionSeconds"] == 14 * 86_400

    return infra.queue.url.apply(check)


@pulumi.runtime.test
def test_notification_only_for_emails_prefix():
    def check(_):
        queues = _get("bucket-notification")["queues"]
        assert queues[0]["filterPrefix"] == "emails/"

    return infra.bucket.bucket.apply(check)


@pulumi.runtime.test
def test_sqs_reports_partial_failures():
    def check(_):
        mapping = _get("processor-sqs")
        assert mapping["functionResponseTypes"] == ["ReportBatchItemFailures"]
        assert mapping["batchSize"] == 1
        assert mapping["scalingConfig"]["maximumConcurrency"] == 5

    return infra.processor.arn.apply(check)


@pulumi.runtime.test
def test_scheduler_starts_disabled_every_5_minutes():
    def check(_):
        schedule = _get("collector-schedule")
        assert schedule["state"] == "DISABLED"
        assert schedule["scheduleExpression"] == "rate(5 minutes)"

    return infra.collector.arn.apply(check)


@pulumi.runtime.test
def test_bucket_is_private_and_encrypted():
    def check(_):
        pab = _get("bucket-public-access")
        assert all(
            pab[k] for k in ("blockPublicAcls", "blockPublicPolicy", "ignorePublicAcls", "restrictPublicBuckets")
        )
        assert _get("bucket-encryption")["rules"][0]["applyServerSideEncryptionByDefault"]["sseAlgorithm"] == "AES256"

    return infra.bucket.bucket.apply(check)


@pulumi.runtime.test
def test_processor_policy_is_least_privilege():
    def check(_):
        statements = json.loads(_get("processor-role-policy")["policy"])["Statement"]
        actions = {a for s in statements for a in ([s["Action"]] if isinstance(s["Action"], str) else s["Action"])}
        assert "s3:DeleteObject" not in actions and "*" not in actions
        assert "secretsmanager:GetSecretValue" not in actions

    return infra.processor.arn.apply(check)


@pulumi.runtime.test
def test_alarms():
    def check(_):
        names = {n for n, (t, _o) in created.items() if t == "aws:cloudwatch/metricAlarm:MetricAlarm"}
        assert names == {"collector-errors", "processor-errors", "dlq-messages", "queue-age"}

    return infra.alerts.arn.apply(check)
