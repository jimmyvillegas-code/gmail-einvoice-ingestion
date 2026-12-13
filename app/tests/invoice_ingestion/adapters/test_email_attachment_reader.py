from invoice_ingestion.adapters import EmailAttachmentReader
from tests.support import Samples


class TestEmailAttachmentReader:
    def test_returns_only_attachments_with_their_bytes(self) -> None:
        attachments = EmailAttachmentReader().read(Samples.email({"fe.zip": b"PK\x03\x04data"}))
        assert [(item.filename, item.data) for item in attachments] == [("fe.zip", b"PK\x03\x04data")]
