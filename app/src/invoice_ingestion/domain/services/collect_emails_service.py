"""Downloads new e-mails with attachments from the mailbox."""

import logging

from invoice_ingestion.domain.constants import SAFETY_MARGIN_MS
from invoice_ingestion.domain.entities import CollectResult, MailRecord, SyncCursor
from invoice_ingestion.domain.services import StorageKeyService
from invoice_ingestion.domain.value_objects import MailId
from invoice_ingestion.ports import (
    Clock,
    ExecutionBudget,
    MailRepository,
    MailSource,
    ObjectStore,
    SyncCursorRepository,
)

logger = logging.getLogger(__name__)


class CollectEmailsService:
    def __init__(
        self,
        *,
        mailbox: str,
        base_query: str,
        lookback_days: int,
        source: MailSource,
        store: ObjectStore,
        mails: MailRepository,
        cursors: SyncCursorRepository,
        clock: Clock,
    ) -> None:
        self._mailbox = mailbox
        self._base_query = base_query
        self._lookback_days = lookback_days
        self._source = source
        self._store = store
        self._mails = mails
        self._cursors = cursors
        self._clock = clock

    def execute(self, budget: ExecutionBudget) -> CollectResult:
        started = self._clock.now_epoch()
        cursor = self._cursors.get(self._mailbox) or SyncCursor(self._mailbox)
        query = f"{self._base_query} after:{cursor.window_start(started, self._lookback_days)}"
        saved = skipped = 0

        for message_id in self._source.list_message_ids(query):
            if budget.remaining_ms() < SAFETY_MARGIN_MS:
                logger.warning("Out of time; the cursor is kept. saved=%s skipped=%s", saved, skipped)
                return CollectResult(saved, skipped, complete=False)
            mail_id = MailId(self._mailbox, message_id)
            key = StorageKeyService.email_key(mail_id)
            if self._store.exists(key):
                skipped += 1
                continue
            self._store.put(key, self._source.fetch_raw(message_id), "message/rfc822")
            self._mails.register_download(MailRecord(mail_id, key))
            saved += 1

        self._cursors.save(cursor.advanced_to(started))
        logger.info("Synchronization complete: saved=%s skipped=%s", saved, skipped)
        return CollectResult(saved, skipped, complete=True)
