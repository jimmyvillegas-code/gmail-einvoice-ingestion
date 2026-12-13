from invoice_ingestion.adapters import UblDocumentParser
from invoice_ingestion.domain.enums import RegistrationOutcome
from invoice_ingestion.domain.services import DocumentRegistrationService
from invoice_ingestion.domain.value_objects import MailId
from tests.support import InMemoryDocumentRepository, InMemoryOccurrenceRepository, Samples


class TestDocumentRegistrationService:
    def test_second_registration_is_a_duplicate_with_its_own_occurrence(self) -> None:
        documents = InMemoryDocumentRepository()
        occurrences = InMemoryOccurrenceRepository()
        service = DocumentRegistrationService(documents=documents, occurrences=occurrences)
        document = UblDocumentParser().parse(Samples.invoice_xml()).documents[0]

        first = service.register(document, MailId("inbox", "m1"), "f1", "a.xml", "xml/a.xml")
        second = service.register(document, MailId("inbox", "m2"), "f1", "a.xml", "xml/a.xml")

        assert (first, second) == (RegistrationOutcome.CREATED, RegistrationOutcome.DUPLICATE)
        assert len(documents.documents) == 1
        assert len(occurrences.occurrences) == 2
