"""Rules for the mailbox synchronization window."""

from typing import Final

SECONDS_PER_DAY: Final[int] = 86_400
OVERLAP_SECONDS: Final[int] = 3_600
DEFAULT_LOOKBACK_DAYS: Final[int] = 7
SAFETY_MARGIN_MS: Final[int] = 15_000
