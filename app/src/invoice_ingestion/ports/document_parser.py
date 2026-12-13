"""Parses electronic XML documents."""

from typing import Protocol

from invoice_ingestion.domain.entities import ParsedXml


class DocumentParser(Protocol):
    def parse(self, xml: bytes) -> ParsedXml:
        """Raises InvalidDocumentError when the XML is not a supported document."""
        ...
