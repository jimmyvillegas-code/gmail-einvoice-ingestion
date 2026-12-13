"""Persistence of occurrences (e-mail to document traceability)."""

from typing import Protocol

from invoice_ingestion.domain.entities import Occurrence


class OccurrenceRepository(Protocol):
    def add_if_absent(self, occurrence: Occurrence) -> bool:
        ...
