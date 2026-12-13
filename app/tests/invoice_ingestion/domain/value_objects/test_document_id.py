from invoice_ingestion.domain.enums import DocumentType
from invoice_ingestion.domain.value_objects import Cufe, DocumentId, Nit


class TestDocumentId:
    def test_is_deterministic(self) -> None:
        first = DocumentId.from_identity(DocumentType.INVOICE, Nit("900123456"), Cufe("c1"))
        second = DocumentId.from_identity(DocumentType.INVOICE, Nit("900.123.456"), Cufe("c1"))
        assert first == second

    def test_changes_with_the_document_type(self) -> None:
        invoice = DocumentId.from_identity(DocumentType.INVOICE, None, Cufe("c1"))
        credit_note = DocumentId.from_identity(DocumentType.CREDIT_NOTE, None, Cufe("c1"))
        assert invoice != credit_note
