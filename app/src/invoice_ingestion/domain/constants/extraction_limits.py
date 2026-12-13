"""Safety limits for attachment decompression."""

from typing import Final

MAX_TOTAL_BYTES: Final[int] = 100 * 1_024 * 1_024
MAX_ENTRY_BYTES: Final[int] = 25 * 1_024 * 1_024
MAX_ENTRIES: Final[int] = 300
MAX_DEPTH: Final[int] = 3
