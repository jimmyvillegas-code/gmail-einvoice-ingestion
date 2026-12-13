import pytest

from invoice_ingestion.domain.exceptions import InvalidValueError
from invoice_ingestion.domain.value_objects import Cufe


class TestCufe:
    def test_strips_spaces(self) -> None:
        assert str(Cufe("  abc  ")) == "abc"

    def test_rejects_blank_values(self) -> None:
        with pytest.raises(InvalidValueError):
            Cufe("   ")
