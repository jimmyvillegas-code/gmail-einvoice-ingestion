import pytest

from invoice_ingestion.domain.exceptions import InvalidStorageKeyError
from invoice_ingestion.domain.services import StorageKeyService
from invoice_ingestion.domain.value_objects import MailId


class TestStorageKeyService:
    def test_email_key_round_trips(self) -> None:
        mail_id = MailId("inbox", "m1")
        assert StorageKeyService.parse_email_key(StorageKeyService.email_key(mail_id)) == mail_id

    @pytest.mark.parametrize("key", ["xml/inbox/m1.eml", "emails/m1.eml", "emails/inbox/m1.txt", "emails/a/b/c.eml"])
    def test_rejects_keys_outside_emails(self, key: str) -> None:
        with pytest.raises(InvalidStorageKeyError):
            StorageKeyService.parse_email_key(key)

    def test_attachment_key_cannot_escape_its_folder(self) -> None:
        key = StorageKeyService.attachment_key(MailId("inbox", "m1"), "f" * 64, "../../x.zip")
        assert key == f"attachments/inbox/m1/{'f' * 16}-.._.._x.zip"
