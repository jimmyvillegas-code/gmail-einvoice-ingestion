"""Extracts XML files from plain or compressed attachments."""

from typing import Protocol

from invoice_ingestion.domain.entities import ExtractionResult


class ArchiveExtractor(Protocol):
    def extract(self, filename: str, data: bytes) -> ExtractionResult:
        ...
