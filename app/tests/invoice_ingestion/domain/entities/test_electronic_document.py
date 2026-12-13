import pytest

from invoice_ingestion.domain.entities import ElectronicDocument
from invoice_ingestion.domain.enums import DocumentType
from invoice_ingestion.domain.exceptions import MissingCufeError


class TestElectronicDocument:
    def test_without_cufe_cannot_be_identified(self) -> None:
        document = ElectronicDocument(DocumentType.INVOICE, "FE-1", None, None, None, None, None, None, None, b"<x/>")
        assert not document.is_identifiable
        with pytest.raises(MissingCufeError):
            _ = document.id
