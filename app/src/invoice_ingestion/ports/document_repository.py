"""Persistence of electronic documents."""

from typing import Protocol

from invoice_ingestion.domain.entities import ElectronicDocument
from invoice_ingestion.domain.value_objects import DocumentId


class DocumentRepository(Protocol):
    def add_if_absent(self, document: ElectronicDocument, xml_location: str) -> bool:
        """Stores the document only if it does not exist yet. Returns True when it was created."""
        ...

    def exists(self, document_id: DocumentId) -> bool:
        ...
