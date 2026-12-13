from invoice_ingestion.domain.entities import Occurrence
from invoice_ingestion.domain.value_objects import DocumentId, MailId


class TestOccurrence:
    def test_same_document_in_two_mails_are_two_occurrences(self) -> None:
        first = Occurrence(DocumentId("d"), MailId("inbox", "m1"), "f", "a.xml")
        second = Occurrence(DocumentId("d"), MailId("inbox", "m2"), "f", "a.xml")
        assert first.id != second.id
