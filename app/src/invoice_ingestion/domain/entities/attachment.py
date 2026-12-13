"""E-mail attachment."""

import dataclasses
import hashlib


@dataclasses.dataclass(frozen=True, slots=True)
class Attachment:
    filename: str
    data: bytes

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self.data).hexdigest()
