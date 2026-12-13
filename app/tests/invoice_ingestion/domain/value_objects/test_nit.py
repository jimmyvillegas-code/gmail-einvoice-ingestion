import pytest

from invoice_ingestion.domain.exceptions import InvalidValueError
from invoice_ingestion.domain.value_objects import Nit


class TestNit:
    def test_removes_dots_and_spaces(self) -> None:
        assert Nit(" 900.123.456-7 ").value == "900123456-7"

    @pytest.mark.parametrize("value", ["", "12", "900 123", "9" * 21, "900;123"])
    def test_rejects_malformed_values(self, value: str) -> None:
        with pytest.raises(InvalidValueError):
            Nit(value)
