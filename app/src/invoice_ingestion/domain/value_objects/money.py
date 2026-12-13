"""Monetary value with decimal precision. The currency is data, not part of a name."""

import dataclasses
import decimal

from invoice_ingestion.domain.exceptions import InvalidValueError


@dataclasses.dataclass(frozen=True, slots=True)
class Money:
    amount: decimal.Decimal
    currency: str | None = None

    @classmethod
    def parse(cls, text: str, currency: str | None = None) -> "Money":
        try:
            return cls(decimal.Decimal(text.strip()), currency)
        except decimal.InvalidOperation as error:
            raise InvalidValueError(f"Invalid amount: {text!r}") from error

    def __add__(self, other: "Money") -> "Money":
        return Money(self.amount + other.amount, self.currency or other.currency)

    def __str__(self) -> str:
        return str(self.amount)
