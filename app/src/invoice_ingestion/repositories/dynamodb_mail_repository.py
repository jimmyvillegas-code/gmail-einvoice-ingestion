"""MailRepository on DynamoDB (MAIL# items)."""

from invoice_ingestion.domain.entities import MailRecord
from invoice_ingestion.ports import Clock
from invoice_ingestion.repositories import DynamoDbTable, Item


class DynamoDbMailRepository:
    def __init__(self, table: DynamoDbTable, clock: Clock) -> None:
        self._table = table
        self._clock = clock

    def register_download(self, record: MailRecord) -> None:
        self._table.put_if_absent(self._to_item(record, "downloaded_at"))

    def save(self, record: MailRecord) -> None:
        item = self._to_item(record, "processed_at")
        item.update(
            documents=record.summary.documents,
            duplicates=record.summary.duplicates,
            rejected=record.summary.rejected,
        )
        self._table.put(item)

    def _to_item(self, record: MailRecord, timestamp_field: str) -> Item:
        return {
            "pk": f"MAIL#{record.mail_id.mailbox}#{record.mail_id.message_id}",
            "status": record.status.value,
            "s3_key": record.storage_key,
            timestamp_field: self._clock.now_iso(),
        }
