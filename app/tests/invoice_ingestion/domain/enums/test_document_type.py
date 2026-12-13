from invoice_ingestion.domain.enums import DocumentType


class TestDocumentType:
    def test_maps_the_ubl_roots(self) -> None:
        assert DocumentType.from_ubl_root("CreditNote") is DocumentType.CREDIT_NOTE
        assert DocumentType.from_ubl_root("Order") is None
