from invoice_ingestion.domain.constants import OVERLAP_SECONDS, SECONDS_PER_DAY
from invoice_ingestion.domain.entities import SyncCursor


class TestSyncCursor:
    def test_first_run_looks_back_the_configured_days(self) -> None:
        assert SyncCursor("inbox").window_start(1_000_000, 2) == 1_000_000 - 2 * SECONDS_PER_DAY - OVERLAP_SECONDS

    def test_later_runs_overlap_the_last_sync(self) -> None:
        assert SyncCursor("inbox", 500_000).window_start(1_000_000, 7) == 500_000 - OVERLAP_SECONDS

    def test_advancing_does_not_mutate_the_cursor(self) -> None:
        cursor = SyncCursor("inbox", 1)
        assert cursor.advanced_to(9).last_sync_epoch == 9
        assert cursor.last_sync_epoch == 1
