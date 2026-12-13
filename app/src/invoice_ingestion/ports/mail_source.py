"""Source of e-mails."""

from collections.abc import Iterator
from typing import Protocol


class MailSource(Protocol):
    def list_message_ids(self, query: str) -> Iterator[str]:
        ...

    def fetch_raw(self, message_id: str) -> bytes:
        """Full message in MIME format (RFC 822)."""
        ...
