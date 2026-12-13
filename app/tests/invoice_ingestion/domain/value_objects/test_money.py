import decimal

import pytest

from invoice_ingestion.domain.exceptions import InvalidValueError
from invoice_ingestion.domain.value_objects import Money


class TestMoney:
    def test_parses_without_losing_precision(self) -> None:
        assert Money.parse("0.10", "COP") + Money.parse("0.20") == Money(decimal.Decimal("0.30"), "COP")

    def test_rejects_text_that_is_not_a_number(self) -> None:
        with pytest.raises(InvalidValueError):
            Money.parse("ten")
