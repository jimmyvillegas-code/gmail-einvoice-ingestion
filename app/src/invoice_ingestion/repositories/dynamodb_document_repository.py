"""DocumentRepository on DynamoDB (DOC# items)."""

from invoice_ingestion.domain.entities import ElectronicDocument
from invoice_ingestion.domain.value_objects import DocumentId
from invoice_ingestion.ports import Clock
from invoice_ingestion.repositories import DynamoDbTable, Item


class DynamoDbDocumentRepository:
    def __init__(self, table: DynamoDbTable, clock: Clock) -> None:
        self._table = table
        self._clock = clock

    def add_if_absent(self, document: ElectronicDocument, xml_location: str) -> bool:
        return self._table.put_if_absent(self._to_item(document, xml_location))

    def exists(self, document_id: DocumentId) -> bool:
        return self._table.get(self._key(document_id)) is not None

    @staticmethod
    def _key(document_id: DocumentId) -> str:
        return f"DOC#{document_id}"

    def _to_item(self, document: ElectronicDocument, xml_location: str) -> Item:
        item: Item = {
            "pk": self._key(document.id),
            "doc_type": document.doc_type.value,
            "number": document.number,
            "uuid": str(document.cufe) if document.cufe else None,
            "issue_date": document.issue_date.isoformat() if document.issue_date else None,
            "supplier_nit": str(document.supplier) if document.supplier else None,
            "customer_nit": str(document.customer) if document.customer else None,
            "currency": document.currency,
            "payable_amount": str(document.payable_amount) if document.payable_amount else None,
            "tax_amount": str(document.tax_amount) if document.tax_amount else None,
            "dian_status": document.dian_status.value,
            "xml_s3_key": xml_location,
            "created_at": self._clock.now_iso(),
        }
        return {key: value for key, value in item.items() if value is not None}
