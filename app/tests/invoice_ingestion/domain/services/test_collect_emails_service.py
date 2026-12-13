from invoice_ingestion.domain.entities import SyncCursor
from invoice_ingestion.domain.services import CollectEmailsService
from tests.support import (
    FakeBudget,
    FakeMailSource,
    FixedClock,
    InMemoryMailRepository,
    InMemoryObjectStore,
    InMemorySyncCursorRepository,
)


class CollectContext:
    def __init__(self, messages: dict[str, bytes], cursor: SyncCursor | None = None) -> None:
        self.source = FakeMailSource(messages)
        self.store = InMemoryObjectStore()
        self.mails = InMemoryMailRepository()
        self.cursors = InMemorySyncCursorRepository(cursor)
        self.clock = FixedClock()
        self.service = CollectEmailsService(
            mailbox="inbox",
            base_query="has:attachment",
            lookback_days=7,
            source=self.source,
            store=self.store,
            mails=self.mails,
            cursors=self.cursors,
            clock=self.clock,
        )


class TestCollectEmailsService:
    def test_saves_new_mails_and_advances_the_cursor(self) -> None:
        context = CollectContext({"m1": b"raw-1", "m2": b"raw-2"}, SyncCursor("inbox", 1_000))
        result = context.service.execute(FakeBudget([60_000]))
        assert (result.saved, result.skipped, result.complete) == (2, 0, True)
        assert context.store.objects["emails/inbox/m1.eml"] == b"raw-1"
        assert context.source.queries == ["has:attachment after:-2600"]
        assert context.cursors.cursor == SyncCursor("inbox", context.clock.epoch)

    def test_skips_mails_already_stored(self) -> None:
        context = CollectContext({"m1": b"raw-1"})
        context.store.objects["emails/inbox/m1.eml"] = b"old"
        result = context.service.execute(FakeBudget([60_000]))
        assert (result.saved, result.skipped) == (0, 1)
        assert context.store.objects["emails/inbox/m1.eml"] == b"old"

    def test_keeps_the_cursor_when_time_runs_out(self) -> None:
        context = CollectContext({"m1": b"raw-1", "m2": b"raw-2"}, SyncCursor("inbox", 1_000))
        result = context.service.execute(FakeBudget([60_000, 1_000]))
        assert (result.saved, result.complete) == (1, False)
        assert context.cursors.cursor == SyncCursor("inbox", 1_000)
