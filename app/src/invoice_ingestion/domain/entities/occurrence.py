"""Each time a document shows up in an e-mail attachment."""

import dataclasses
import hashlib

from invoice_ingestion.domain.value_objects import DocumentId, MailId


@dataclasses.dataclass(frozen=True, slots=True)
class Occurrence:
    document_id: DocumentId
    mail_id: MailId
    attachment_fingerprint: str
    attachment_path: str

    @property
    def id(self) -> str:
        raw = f"{self.document_id}|{self.mail_id.mailbox}|{self.mail_id.message_id}|{self.attachment_fingerprint}"
        return hashlib.sha256(raw.encode()).hexdigest()
