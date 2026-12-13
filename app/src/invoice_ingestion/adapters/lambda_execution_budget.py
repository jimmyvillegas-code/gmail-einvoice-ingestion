"""ExecutionBudget backed by the AWS Lambda context."""

from typing import Any


class LambdaExecutionBudget:
    _UNLIMITED_MS = 15 * 60 * 1_000

    def __init__(self, context: Any) -> None:
        self._context = context

    def remaining_ms(self) -> int:
        if self._context is None:
            return self._UNLIMITED_MS
        return int(self._context.get_remaining_time_in_millis())
