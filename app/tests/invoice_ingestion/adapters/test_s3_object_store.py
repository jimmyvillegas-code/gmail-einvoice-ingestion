from typing import Any

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from invoice_ingestion.adapters import S3ObjectStore
from invoice_ingestion.domain.exceptions import InfrastructureError


class FailingS3Client:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def head_object(self, **kwargs: Any) -> Any:
        raise self.error

    def put_object(self, **kwargs: Any) -> Any:
        raise self.error


def client_error(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": code}}, "HeadObject")


class TestS3ObjectStore:
    def test_missing_object_is_not_an_error(self) -> None:
        assert not S3ObjectStore(FailingS3Client(client_error("404")), "bucket").exists("k")

    def test_access_denied_becomes_an_infrastructure_error(self) -> None:
        with pytest.raises(InfrastructureError) as raised:
            S3ObjectStore(FailingS3Client(client_error("AccessDenied")), "bucket").exists("k")
        assert isinstance(raised.value.__cause__, ClientError)

    def test_network_failures_become_an_infrastructure_error(self) -> None:
        with pytest.raises(InfrastructureError):
            S3ObjectStore(FailingS3Client(EndpointConnectionError(endpoint_url="x")), "bucket").put("k", b"")

    def test_unexpected_errors_are_not_disguised(self) -> None:
        with pytest.raises(ValueError):
            S3ObjectStore(FailingS3Client(ValueError("bug")), "bucket").exists("k")
