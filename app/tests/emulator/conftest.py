"""Real S3 and DynamoDB resources on the local AWS Emulator; never on a real account."""

import os
import uuid
from collections.abc import Iterator
from typing import Any

import boto3
import pytest

from invoice_ingestion.repositories import DynamoDbTable

EMULATOR_PREFIX = "https://127.0.0.1"


class EmulatorGuard:
    @staticmethod
    def is_running() -> bool:
        return os.environ.get("AWS_ENDPOINT_URL", "").startswith(EMULATOR_PREFIX)


@pytest.fixture
def bucket() -> Iterator[tuple[Any, str]]:
    if not EmulatorGuard.is_running():
        pytest.skip("AWS Emulator is not running (AWS_ENDPOINT_URL must point to 127.0.0.1)")
    client = boto3.client("s3")
    name = f"emulator-test-{uuid.uuid4().hex[:12]}"
    client.create_bucket(Bucket=name)
    yield client, name
    for item in client.list_objects_v2(Bucket=name).get("Contents", []):
        client.delete_object(Bucket=name, Key=item["Key"])
    client.delete_bucket(Bucket=name)


@pytest.fixture
def table() -> Iterator[DynamoDbTable]:
    if not EmulatorGuard.is_running():
        pytest.skip("AWS Emulator is not running (AWS_ENDPOINT_URL must point to 127.0.0.1)")
    client = boto3.client("dynamodb")
    name = f"emulator-test-{uuid.uuid4().hex[:12]}"
    client.create_table(
        TableName=name,
        AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
        KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
        BillingMode="PAY_PER_REQUEST",
    )
    client.get_waiter("table_exists").wait(TableName=name)
    yield DynamoDbTable(boto3.resource("dynamodb").Table(name))
    client.delete_table(TableName=name)
