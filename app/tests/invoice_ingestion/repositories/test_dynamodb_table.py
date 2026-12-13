from typing import Any

import pytest
from botocore.exceptions import ClientError

from invoice_ingestion.domain.exceptions import InfrastructureError
from invoice_ingestion.repositories import DynamoDbTable


class FailingTable:
    def __init__(self, code: str) -> None:
        self.code = code

    def put_item(self, **kwargs: Any) -> Any:
        raise ClientError({"Error": {"Code": self.code, "Message": self.code}}, "PutItem")


class TestDynamoDbTable:
    def test_existing_item_is_reported_as_not_created(self) -> None:
        assert not DynamoDbTable(FailingTable("ConditionalCheckFailedException")).put_if_absent({"pk": "DOC#1"})

    def test_throttling_becomes_an_infrastructure_error(self) -> None:
        with pytest.raises(InfrastructureError):
            DynamoDbTable(FailingTable("ProvisionedThroughputExceededException")).put_if_absent({"pk": "DOC#1"})
