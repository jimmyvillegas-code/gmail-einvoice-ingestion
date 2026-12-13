"""System clock."""

from typing import Protocol


class Clock(Protocol):
    def now_epoch(self) -> int:
        ...

    def now_iso(self) -> str:
        ...
