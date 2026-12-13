"""Record of a downloaded e-mail and its processing result."""

import dataclasses

from invoice_ingestion.domain.enums import MailStatus
from invoice_ingestion.domain.value_objects import MailId, ProcessingSummary


@dataclasses.dataclass(slots=True)
class MailRecord:
    mail_id: MailId
    storage_key: str
    status: MailStatus = MailStatus.DOWNLOADED
    summary: ProcessingSummary = dataclasses.field(default_factory=ProcessingSummary)

    def mark_processed(self, summary: ProcessingSummary) -> None:
        self.summary = summary
        self.status = MailStatus.PROCESSED
