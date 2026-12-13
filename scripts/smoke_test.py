"""End-to-end check of a deployed stack: S3 -> SQS -> Lambda Processor -> S3 + DynamoDB."""

import argparse
import io
import pathlib
import sys
import time
import uuid
import zipfile
from email.message import EmailMessage
from typing import Any

import boto3

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app" / "src"))

from invoice_ingestion.domain.enums import DocumentType  # noqa: E402
from invoice_ingestion.domain.services import StorageKeyService  # noqa: E402
from invoice_ingestion.domain.value_objects import Cufe, DocumentId, MailId, Nit  # noqa: E402

SUPPLIER_NIT = "900123456"
MAILBOX = "smoke"
POLL_SECONDS = 5
TIMEOUT_SECONDS = 180


class SmokeEmailFactory:
    @staticmethod
    def invoice_xml(cufe: str) -> bytes:
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:ID>SMOKE-1</cbc:ID>
  <cbc:UUID>{cufe}</cbc:UUID>
  <cbc:IssueDate>2026-12-13</cbc:IssueDate>
  <cbc:DocumentCurrencyCode>COP</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty><cac:Party><cac:PartyTaxScheme>
    <cbc:CompanyID>{SUPPLIER_NIT}</cbc:CompanyID>
  </cac:PartyTaxScheme></cac:Party></cac:AccountingSupplierParty>
  <cac:TaxTotal><cbc:TaxAmount currencyID="COP">19000.00</cbc:TaxAmount></cac:TaxTotal>
  <cac:LegalMonetaryTotal><cbc:PayableAmount currencyID="COP">119000.00</cbc:PayableAmount></cac:LegalMonetaryTotal>
</Invoice>""".encode()

    @classmethod
    def email(cls, cufe: str) -> bytes:
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            zipped.writestr("invoice.xml", cls.invoice_xml(cufe))
        message = EmailMessage()
        message["From"] = "supplier@example.com"
        message["To"] = "invoices@example.com"
        message["Subject"] = "Smoke test invoice"
        message.set_content("Smoke test.")
        message.add_attachment(archive.getvalue(), maintype="application", subtype="zip", filename="invoice.zip")
        return message.as_bytes()


class SmokeTest:
    def __init__(self, bucket: str, table: str, dlq_url: str) -> None:
        self._s3 = boto3.client("s3")
        self._table: Any = boto3.resource("dynamodb").Table(table)
        self._sqs = boto3.client("sqs")
        self._bucket = bucket
        self._dlq_url = dlq_url
        self._failures = 0

    def run(self) -> int:
        cufe = f"smoke-{uuid.uuid4().hex}"
        document_id = DocumentId.from_identity(DocumentType.INVOICE, Nit(SUPPLIER_NIT), Cufe(cufe))
        email = SmokeEmailFactory.email(cufe)

        first = self._upload(email)
        first_item = self._wait_processed(first)
        self._check("first e-mail processed", first_item is not None)
        self._check("one new document registered", bool(first_item) and int(first_item["documents"]) == 1)
        self._check("document stored in DynamoDB", self._item(f"DOC#{document_id}") is not None)
        self._check("document XML stored in S3", self._exists(f"xml/invoice/{document_id}.xml"))

        second = self._upload(email)
        second_item = self._wait_processed(second)
        self._check(
            "same invoice again counted as duplicate", bool(second_item) and int(second_item["duplicates"]) == 1
        )

        self._check("dead-letter queue is empty", self._dlq_messages() == 0)
        print(f"\n{'ALL CHECKS PASSED' if self._failures == 0 else f'{self._failures} CHECK(S) FAILED'}")
        return 1 if self._failures else 0

    def _upload(self, email: bytes) -> MailId:
        mail_id = MailId(MAILBOX, f"smoke-{uuid.uuid4().hex[:12]}")
        key = StorageKeyService.email_key(mail_id)
        self._s3.put_object(Bucket=self._bucket, Key=key, Body=email, ServerSideEncryption="AES256")
        print(f"uploaded s3://{self._bucket}/{key}")
        return mail_id

    def _wait_processed(self, mail_id: MailId) -> dict[str, Any] | None:
        deadline = time.monotonic() + TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            item = self._item(f"MAIL#{mail_id.mailbox}#{mail_id.message_id}")
            if item is not None and item.get("status") == "PROCESSED":
                return item
            time.sleep(POLL_SECONDS)
        return None

    def _item(self, pk: str) -> dict[str, Any] | None:
        item: dict[str, Any] | None = self._table.get_item(Key={"pk": pk}).get("Item")
        return item

    def _exists(self, key: str) -> bool:
        listed = self._s3.list_objects_v2(Bucket=self._bucket, Prefix=key)
        return int(listed.get("KeyCount", 0)) > 0

    def _dlq_messages(self) -> int:
        attributes = self._sqs.get_queue_attributes(
            QueueUrl=self._dlq_url,
            AttributeNames=["ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"],
        )["Attributes"]
        return sum(int(value) for value in attributes.values())

    def _check(self, name: str, passed: bool) -> None:
        print(f"[{'OK' if passed else 'FAIL'}] {name}")
        self._failures += 0 if passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--dlq-url", required=True)
    arguments = parser.parse_args()
    smoke_test = SmokeTest(bucket=arguments.bucket, table=arguments.table, dlq_url=arguments.dlq_url)
    sys.exit(smoke_test.run())
