"""OccurrenceRepository on DynamoDB (OCC# items)."""

from invoice_ingestion.domain.entities import Occurrence
from invoice_ingestion.ports import Clock
from invoice_ingestion.repositories import DynamoDbTable


class DynamoDbOccurrenceRepository:
    def __init__(self, table: DynamoDbTable, clock: Clock) -> None:
        self._table = table
        self._clock = clock

    def add_if_absent(self, occurrence: Occurrence) -> bool:
        return self._table.put_if_absent(
            {
                "pk": f"OCC#{occurrence.id}",
                "doc": f"DOC#{occurrence.document_id}",
                "mail": f"MAIL#{occurrence.mail_id.mailbox}#{occurrence.mail_id.message_id}",
                "attachment": occurrence.attachment_path,
                "created_at": self._clock.now_iso(),
            }
        )
