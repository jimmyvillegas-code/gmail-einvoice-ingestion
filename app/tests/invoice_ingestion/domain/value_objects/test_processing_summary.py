from invoice_ingestion.domain.enums import RegistrationOutcome
from invoice_ingestion.domain.value_objects import ProcessingSummary


class TestProcessingSummary:
    def test_counts_each_outcome(self) -> None:
        summary = ProcessingSummary()
        summary.record(RegistrationOutcome.CREATED)
        summary.record(RegistrationOutcome.DUPLICATE)
        summary.record_rejection()
        assert (summary.documents, summary.duplicates, summary.rejected) == (1, 1, 1)
