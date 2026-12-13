"""Persistence of e-mail records."""

from typing import Protocol

from invoice_ingestion.domain.entities import MailRecord


class MailRepository(Protocol):
    def register_download(self, record: MailRecord) -> None:
        ...

    def save(self, record: MailRecord) -> None:
        ...
