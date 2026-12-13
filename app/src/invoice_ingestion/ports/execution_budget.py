"""Remaining execution time."""

from typing import Protocol


class ExecutionBudget(Protocol):
    def remaining_ms(self) -> int:
        ...
