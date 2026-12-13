"""Reads the attachments of a MIME message."""

from typing import Protocol

from invoice_ingestion.domain.entities import Attachment


class AttachmentReader(Protocol):
    def read(self, raw_message: bytes) -> list[Attachment]:
        ...
