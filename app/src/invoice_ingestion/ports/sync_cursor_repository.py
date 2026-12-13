"""Persistence of the synchronization cursor."""

from typing import Protocol

from invoice_ingestion.domain.entities import SyncCursor


class SyncCursorRepository(Protocol):
    def get(self, mailbox: str) -> SyncCursor | None:
        ...

    def save(self, cursor: SyncCursor) -> None:
        ...
