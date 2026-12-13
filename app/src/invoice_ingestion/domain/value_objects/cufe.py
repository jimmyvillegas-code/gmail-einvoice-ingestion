"""CUFE/CUDE: unique document identifier declared by the supplier."""

import dataclasses

from invoice_ingestion.domain.exceptions import InvalidValueError


@dataclasses.dataclass(frozen=True, slots=True)
class Cufe:
    value: str

    def __post_init__(self) -> None:
        cleaned = self.value.strip()
        if not cleaned:
            raise InvalidValueError("CUFE/CUDE cannot be empty")
        object.__setattr__(self, "value", cleaned)

    def __str__(self) -> str:
        return self.value
