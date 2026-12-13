"""ObjectStore backed by Amazon S3."""

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from invoice_ingestion.domain.exceptions import InfrastructureError


class S3ObjectStore:
    _NOT_FOUND = frozenset({"404", "NoSuchKey", "NotFound"})

    def __init__(self, client: Any, bucket: str) -> None:
        self._client = client
        self._bucket = bucket

    def exists(self, key: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in self._NOT_FOUND:
                return False
            raise InfrastructureError(f"S3 head_object {key}") from error
        except BotoCoreError as error:
            raise InfrastructureError(f"S3 head_object {key}") from error
        return True

    def get(self, key: str) -> bytes:
        try:
            body: bytes = self._client.get_object(Bucket=self._bucket, Key=key)["Body"].read()
        except (ClientError, BotoCoreError) as error:
            raise InfrastructureError(f"S3 get_object {key}") from error
        return body

    def put(self, key: str, body: bytes, content_type: str = "application/octet-stream") -> None:
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=body,
                ContentType=content_type,
                ServerSideEncryption="AES256",
            )
        except (ClientError, BotoCoreError) as error:
            raise InfrastructureError(f"S3 put_object {key}") from error
