"""Result of one collector run."""

import dataclasses


@dataclasses.dataclass(frozen=True, slots=True)
class CollectResult:
    saved: int
    skipped: int
    complete: bool
