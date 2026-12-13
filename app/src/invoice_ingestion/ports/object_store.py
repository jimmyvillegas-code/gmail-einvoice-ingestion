"""Object storage."""

from typing import Protocol


class ObjectStore(Protocol):
    def exists(self, key: str) -> bool:
        ...

    def get(self, key: str) -> bytes:
        ...

    def put(self, key: str, body: bytes, content_type: str = "application/octet-stream") -> None:
        ...
