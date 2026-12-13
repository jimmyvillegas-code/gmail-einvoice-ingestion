"""Totals of processing one e-mail."""

import dataclasses

from invoice_ingestion.domain.enums import RegistrationOutcome


@dataclasses.dataclass(slots=True)
class ProcessingSummary:
    documents: int = 0
    duplicates: int = 0
    rejected: int = 0

    def record(self, outcome: RegistrationOutcome) -> None:
        if outcome is RegistrationOutcome.CREATED:
            self.documents += 1
        else:
            self.duplicates += 1

    def record_rejection(self) -> None:
        self.rejected += 1
