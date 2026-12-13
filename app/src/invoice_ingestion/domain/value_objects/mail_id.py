"""Identifier of an e-mail within a mailbox."""

import dataclasses

from invoice_ingestion.domain.exceptions import InvalidValueError


@dataclasses.dataclass(frozen=True, slots=True)
class MailId:
    mailbox: str
    message_id: str

    def __post_init__(self) -> None:
        if not self.mailbox or not self.message_id or "/" in self.message_id:
            raise InvalidValueError(f"Invalid mail identifier: {self.mailbox}/{self.message_id}")
