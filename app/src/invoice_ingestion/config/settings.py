"""Settings read from the Lambda environment variables."""

import dataclasses
import os

from invoice_ingestion.domain.constants import DEFAULT_LOOKBACK_DAYS


@dataclasses.dataclass(frozen=True, slots=True)
class Settings:
    bucket_name: str
    table_name: str
    mailbox_id: str
    gmail_secret_id: str
    gmail_query: str
    lookback_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            bucket_name=os.environ["BUCKET_NAME"],
            table_name=os.environ["TABLE_NAME"],
            mailbox_id=os.environ.get("MAILBOX_ID", "invoices"),
            gmail_secret_id=os.environ.get("GMAIL_SECRET_ID", ""),
            gmail_query=os.environ.get("GMAIL_QUERY", "has:attachment"),
            lookback_days=int(os.environ.get("INITIAL_LOOKBACK_DAYS", str(DEFAULT_LOOKBACK_DAYS))),
        )
