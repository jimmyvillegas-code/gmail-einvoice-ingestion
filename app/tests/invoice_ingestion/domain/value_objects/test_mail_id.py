import pytest

from invoice_ingestion.domain.exceptions import InvalidValueError
from invoice_ingestion.domain.value_objects import MailId


class TestMailId:
    @pytest.mark.parametrize(("mailbox", "message_id"), [("", "m1"), ("inbox", ""), ("inbox", "a/b")])
    def test_rejects_values_that_would_break_the_storage_key(self, mailbox: str, message_id: str) -> None:
        with pytest.raises(InvalidValueError):
            MailId(mailbox, message_id)
