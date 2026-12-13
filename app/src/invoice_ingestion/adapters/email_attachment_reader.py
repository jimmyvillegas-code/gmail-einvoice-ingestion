"""AttachmentReader based on the standard library MIME parser."""

from email import policy
from email.message import EmailMessage
from email.parser import BytesParser

from invoice_ingestion.domain.entities import Attachment


class EmailAttachmentReader:
    def read(self, raw_message: bytes) -> list[Attachment]:
        message = BytesParser(policy=policy.default).parsebytes(raw_message)
        if not isinstance(message, EmailMessage):
            return []
        attachments: list[Attachment] = []
        for index, part in enumerate(message.iter_attachments()):
            payload = part.get_payload(decode=True)
            data = payload if isinstance(payload, bytes) else b""
            attachments.append(Attachment(part.get_filename() or f"attachment-{index}", data))
        return attachments
