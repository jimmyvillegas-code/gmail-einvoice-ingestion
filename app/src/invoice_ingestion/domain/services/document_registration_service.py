"""Registers a document without duplicating it and keeps traceability."""

from invoice_ingestion.domain.entities import ElectronicDocument, Occurrence
from invoice_ingestion.domain.enums import RegistrationOutcome
from invoice_ingestion.domain.value_objects import MailId
from invoice_ingestion.ports import DocumentRepository, OccurrenceRepository


class DocumentRegistrationService:
    def __init__(self, documents: DocumentRepository, occurrences: OccurrenceRepository) -> None:
        self._documents = documents
        self._occurrences = occurrences

    def register(
        self,
        document: ElectronicDocument,
        mail_id: MailId,
        attachment_fingerprint: str,
        attachment_path: str,
        xml_location: str,
    ) -> RegistrationOutcome:
        """Raises MissingCufeError when the document cannot be identified."""
        created = self._documents.add_if_absent(document, xml_location)
        occurrence = Occurrence(document.id, mail_id, attachment_fingerprint, attachment_path)
        self._occurrences.add_if_absent(occurrence)
        return RegistrationOutcome.CREATED if created else RegistrationOutcome.DUPLICATE
