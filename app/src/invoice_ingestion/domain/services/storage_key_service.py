"""Deterministic object keys in the bucket."""

from invoice_ingestion.domain.constants import (
    ATTACHMENTS_PREFIX,
    EMAIL_EXTENSION,
    EMAILS_PREFIX,
    REJECTED_PREFIX,
    XML_PREFIX,
)
from invoice_ingestion.domain.entities import ElectronicDocument
from invoice_ingestion.domain.exceptions import InvalidStorageKeyError
from invoice_ingestion.domain.value_objects import MailId


class StorageKeyService:
    @staticmethod
    def email_key(mail_id: MailId) -> str:
        return f"{EMAILS_PREFIX}{mail_id.mailbox}/{mail_id.message_id}{EMAIL_EXTENSION}"

    @staticmethod
    def parse_email_key(key: str) -> MailId:
        parts = key.split("/")
        if len(parts) != 3 or f"{parts[0]}/" != EMAILS_PREFIX or not parts[2].endswith(EMAIL_EXTENSION):
            raise InvalidStorageKeyError(f"Key outside {EMAILS_PREFIX}: {key}")
        return MailId(parts[1], parts[2].removesuffix(EMAIL_EXTENSION))

    @staticmethod
    def attachment_key(mail_id: MailId, fingerprint: str, filename: str) -> str:
        safe_name = filename.replace("/", "_")
        return f"{ATTACHMENTS_PREFIX}{mail_id.mailbox}/{mail_id.message_id}/{fingerprint[:16]}-{safe_name}"

    @staticmethod
    def document_xml_key(document: ElectronicDocument) -> str:
        return f"{XML_PREFIX}{document.doc_type.value.lower()}/{document.id}.xml"

    @staticmethod
    def evidence_key(fingerprint: str) -> str:
        return f"{XML_PREFIX}evidence/{fingerprint}.xml"

    @staticmethod
    def rejection_key(mail_id: MailId, fingerprint: str) -> str:
        return f"{REJECTED_PREFIX}{mail_id.mailbox}/{mail_id.message_id}/{fingerprint[:16]}.json"
