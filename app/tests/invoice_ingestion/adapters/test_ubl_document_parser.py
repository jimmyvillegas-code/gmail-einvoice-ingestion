import decimal

import pytest

from invoice_ingestion.adapters import UblDocumentParser
from invoice_ingestion.domain.enums import DocumentType
from invoice_ingestion.domain.exceptions import InvalidDocumentError
from tests.support import Samples


class TestUblDocumentParser:
    def test_reads_the_invoice_fields(self) -> None:
        [document] = UblDocumentParser().parse(Samples.invoice_xml()).documents
        assert document.doc_type is DocumentType.INVOICE
        assert str(document.supplier) == "900123456"
        assert document.payable_amount is not None
        assert document.payable_amount.amount == decimal.Decimal("120_000.00")
        assert document.tax_amount is not None
        assert document.tax_amount.amount == decimal.Decimal("20_000.00")

    def test_reads_debit_notes_from_requested_monetary_total(self) -> None:
        [document] = UblDocumentParser().parse(Samples.invoice_xml(root="DebitNote")).documents
        assert document.doc_type is DocumentType.DEBIT_NOTE
        assert document.payable_amount is not None

    def test_blocks_external_entities(self) -> None:
        xxe = b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><Invoice>&e;</Invoice>'
        with pytest.raises(InvalidDocumentError):
            UblDocumentParser().parse(xxe)

    def test_attached_document_without_invoice_is_invalid(self) -> None:
        with pytest.raises(InvalidDocumentError):
            UblDocumentParser().parse(Samples.attached_document_xml(Samples.application_response_xml()))
