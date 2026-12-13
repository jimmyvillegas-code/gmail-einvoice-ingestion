from invoice_ingestion.domain.entities import MailRecord
from invoice_ingestion.domain.enums import MailStatus
from invoice_ingestion.domain.value_objects import MailId, ProcessingSummary


class TestMailRecord:
    def test_marking_processed_keeps_the_summary(self) -> None:
        record = MailRecord(MailId("inbox", "m1"), "emails/inbox/m1.eml")
        record.mark_processed(ProcessingSummary(documents=2))
        assert record.status is MailStatus.PROCESSED
        assert record.summary.documents == 2
