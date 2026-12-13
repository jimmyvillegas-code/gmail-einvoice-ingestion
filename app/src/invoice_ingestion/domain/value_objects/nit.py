"""NIT: Colombian tax identification number of the supplier or customer."""

import dataclasses
import re
from typing import ClassVar

from invoice_ingestion.domain.exceptions import InvalidValueError


@dataclasses.dataclass(frozen=True, slots=True)
class Nit:
    value: str

    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"^[0-9A-Za-z\-]{3,20}$")

    def __post_init__(self) -> None:
        cleaned = self.value.strip().replace(".", "")
        if not self._PATTERN.match(cleaned):
            raise InvalidValueError(f"Invalid NIT: {self.value!r}")
        object.__setattr__(self, "value", cleaned)

    def __str__(self) -> str:
        return self.value
