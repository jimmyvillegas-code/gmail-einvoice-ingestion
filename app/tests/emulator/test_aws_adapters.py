from typing import Any

from invoice_ingestion.adapters import S3ObjectStore, UblDocumentParser
from invoice_ingestion.domain.entities import MailRecord, SyncCursor
from invoice_ingestion.domain.value_objects import MailId
from invoice_ingestion.repositories import (
    DynamoDbDocumentRepository,
    DynamoDbMailRepository,
    DynamoDbSyncCursorRepository,
    DynamoDbTable,
)
from tests.support import FixedClock, Samples


class TestS3ObjectStoreOnEmulator:
    def test_round_trip_with_server_side_encryption(self, bucket: tuple[Any, str]) -> None:
        client, name = bucket
        store = S3ObjectStore(client, name)
        store.put("emails/inbox/m1.eml", b"raw", "message/rfc822")
        assert store.exists("emails/inbox/m1.eml")
        assert store.get("emails/inbox/m1.eml") == b"raw"
        assert client.head_object(Bucket=name, Key="emails/inbox/m1.eml")["ServerSideEncryption"] == "AES256"

    def test_missing_object_does_not_exist(self, bucket: tuple[Any, str]) -> None:
        client, name = bucket
        assert not S3ObjectStore(client, name).exists("emails/inbox/missing.eml")


class TestDynamoDbRepositoriesOnEmulator:
    def test_document_is_stored_once(self, table: DynamoDbTable) -> None:
        repository = DynamoDbDocumentRepository(table, FixedClock())
        document = UblDocumentParser().parse(Samples.invoice_xml()).documents[0]
        assert repository.add_if_absent(document, "xml/invoice/a.xml")
        assert not repository.add_if_absent(document, "xml/invoice/a.xml")
        assert repository.exists(document.id)

    def test_document_item_keeps_amounts_as_text(self, table: DynamoDbTable) -> None:
        document = UblDocumentParser().parse(Samples.invoice_xml()).documents[0]
        DynamoDbDocumentRepository(table, FixedClock()).add_if_absent(document, "xml/invoice/a.xml")
        item = table.get(f"DOC#{document.id}")
        assert item is not None
        assert item["payable_amount"] == "120000.00"

    def test_sync_cursor_round_trip(self, table: DynamoDbTable) -> None:
        repository = DynamoDbSyncCursorRepository(table, FixedClock())
        assert repository.get("inbox") is None
        repository.save(SyncCursor("inbox", 1_764_547_200))
        assert repository.get("inbox") == SyncCursor("inbox", 1_764_547_200)

    def test_mail_download_is_registered_once(self, table: DynamoDbTable) -> None:
        repository = DynamoDbMailRepository(table, FixedClock())
        record = MailRecord(MailId("inbox", "m1"), "emails/inbox/m1.eml")
        repository.register_download(record)
        repository.register_download(record)
        item = table.get("MAIL#inbox#m1")
        assert item is not None
        assert item["status"] == "DOWNLOADED"
