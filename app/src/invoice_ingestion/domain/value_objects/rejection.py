"""Reason why an attachment or document could not be processed."""

import dataclasses


@dataclasses.dataclass(frozen=True, slots=True)
class Rejection:
    source: str
    reason: str
