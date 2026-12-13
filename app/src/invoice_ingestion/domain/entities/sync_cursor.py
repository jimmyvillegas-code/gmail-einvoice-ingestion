"""How far the mailbox has been synchronized."""

import dataclasses

from invoice_ingestion.domain.constants import OVERLAP_SECONDS, SECONDS_PER_DAY


@dataclasses.dataclass(frozen=True, slots=True)
class SyncCursor:
    mailbox: str
    last_sync_epoch: int | None = None

    def window_start(self, now_epoch: int, lookback_days: int) -> int:
        """Start of the search window, with overlap so no e-mail is missed."""
        if self.last_sync_epoch is None:
            return now_epoch - lookback_days * SECONDS_PER_DAY - OVERLAP_SECONDS
        return self.last_sync_epoch - OVERLAP_SECONDS

    def advanced_to(self, epoch: int) -> "SyncCursor":
        """The cursor only moves forward once every result page has been read."""
        return SyncCursor(self.mailbox, epoch)
