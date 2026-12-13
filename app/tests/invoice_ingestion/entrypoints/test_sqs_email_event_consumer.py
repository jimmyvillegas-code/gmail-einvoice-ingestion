import json
from typing import Any

from invoice_ingestion.adapters import (
    EmailAttachmentReader,
    LibarchiveExtractor,
    SqsEmailEventReader,
    UblDocumentParser,
)
from invoice_ingestion.domain.services import DocumentRegistrationService, ProcessEmailService
from invoice_ingestion.entrypoints import SqsEmailEventConsumer
from tests.support import (
    InMemoryDocumentRepository,
    InMemoryMailRepository,
    InMemoryObjectStore,
    InMemoryOccurrenceRepository,
    Samples,
)


def sqs_event(*keys: str) -> dict[str, Any]:
    records = []
    for index, key in enumerate(keys):
        body = {"Records": [{"s3": {"bucket": {"name": "bucket"}, "object": {"key": key}}}]}
        records.append({"messageId": f"msg-{index}", "body": json.dumps(body)})
    return {"Records": records}


def build_consumer(store: InMemoryObjectStore) -> SqsEmailEventConsumer:
    service = ProcessEmailService(
        store=store,
        reader=EmailAttachmentReader(),
        extractor=LibarchiveExtractor(),
        parser=UblDocumentParser(),
        registration=DocumentRegistrationService(
            documents=InMemoryDocumentRepository(),
            occurrences=InMemoryOccurrenceRepository(),
        ),
        mails=InMemoryMailRepository(),
    )
    return SqsEmailEventConsumer(service=service, reader=SqsEmailEventReader("bucket"))


class TestSqsEmailEventConsumer:
    def test_successful_batch_reports_no_failures(self) -> None:
        store = InMemoryObjectStore()
        store.objects["emails/inbox/m1.eml"] = Samples.email({"fe.xml": Samples.invoice_xml()})
        assert build_consumer(store).consume(sqs_event("emails/inbox/m1.eml")) == {"batchItemFailures": []}

    def test_only_transient_failures_are_retried(self) -> None:
        store = InMemoryObjectStore(fail_on_put=True)
        store.objects["emails/inbox/m1.eml"] = Samples.email({"fe.xml": Samples.invoice_xml()})
        response = build_consumer(store).consume(sqs_event("emails/inbox/m1.eml", "xml/other.xml"))
        assert response == {"batchItemFailures": [{"itemIdentifier": "msg-0"}]}
