"""SyncCursorRepository on DynamoDB (SYNC# items)."""

from invoice_ingestion.domain.entities import SyncCursor
from invoice_ingestion.ports import Clock
from invoice_ingestion.repositories import DynamoDbTable


class DynamoDbSyncCursorRepository:
    def __init__(self, table: DynamoDbTable, clock: Clock) -> None:
        self._table = table
        self._clock = clock

    def get(self, mailbox: str) -> SyncCursor | None:
        item = self._table.get(f"SYNC#{mailbox}")
        if item is None or "last_sync_epoch" not in item:
            return None
        return SyncCursor(mailbox, int(item["last_sync_epoch"]))

    def save(self, cursor: SyncCursor) -> None:
        self._table.put(
            {
                "pk": f"SYNC#{cursor.mailbox}",
                "last_sync_epoch": cursor.last_sync_epoch,
                "updated_at": self._clock.now_iso(),
            }
        )
