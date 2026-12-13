import json

import pytest

from invoice_ingestion.adapters import EmailAttachmentReader, LibarchiveExtractor, UblDocumentParser
from invoice_ingestion.domain.enums import MailStatus
from invoice_ingestion.domain.exceptions import InfrastructureError, InvalidStorageKeyError
from invoice_ingestion.domain.services import DocumentRegistrationService, ProcessEmailService
from tests.support import (
    InMemoryDocumentRepository,
    InMemoryMailRepository,
    InMemoryObjectStore,
    InMemoryOccurrenceRepository,
    Samples,
)

EMAIL_KEY = "emails/inbox/m1.eml"


class ProcessContext:
    def __init__(self, attachments: dict[str, bytes], fail_on_put: bool = False) -> None:
        self.store = InMemoryObjectStore()
        self.store.objects[EMAIL_KEY] = Samples.email(attachments)
        self.store.fail_on_put = fail_on_put
        self.documents = InMemoryDocumentRepository()
        self.mails = InMemoryMailRepository()
        self.service = ProcessEmailService(
            store=self.store,
            reader=EmailAttachmentReader(),
            extractor=LibarchiveExtractor(),
            parser=UblDocumentParser(),
            registration=DocumentRegistrationService(
                documents=self.documents,
                occurrences=InMemoryOccurrenceRepository(),
            ),
            mails=self.mails,
        )


class TestProcessEmailService:
    def test_registers_the_invoice_inside_a_zip(self) -> None:
        context = ProcessContext({"fe.zip": Samples.zip_archive({"fe.xml": Samples.invoice_xml()})})
        summary = context.service.execute(EMAIL_KEY)
        assert (summary.documents, summary.duplicates, summary.rejected) == (1, 0, 0)
        assert len(context.store.keys_with("xml/invoice/")) == 1
        assert len(context.store.keys_with("attachments/inbox/m1/")) == 1
        assert context.mails.saved[0].status is MailStatus.PROCESSED

    def test_the_same_invoice_twice_is_one_document(self) -> None:
        xml = Samples.invoice_xml()
        context = ProcessContext({"a.xml": xml, "b.zip": Samples.zip_archive({"a.xml": xml})})
        summary = context.service.execute(EMAIL_KEY)
        assert (summary.documents, summary.duplicates) == (1, 1)

    def test_attached_document_keeps_the_dian_response_as_evidence(self) -> None:
        attached = Samples.attached_document_xml(Samples.invoice_xml(), Samples.application_response_xml())
        context = ProcessContext({"ad.xml": attached})
        summary = context.service.execute(EMAIL_KEY)
        assert summary.documents == 1
        assert len(context.store.keys_with("xml/evidence/")) == 1

    def test_rejects_documents_without_cufe(self) -> None:
        context = ProcessContext({"fe.xml": Samples.invoice_xml(cufe=None)})
        summary = context.service.execute(EMAIL_KEY)
        assert (summary.documents, summary.rejected) == (0, 1)
        [rejection_key] = context.store.keys_with("rejected/")
        assert "CUFE" in json.loads(context.store.objects[rejection_key])["reason"]

    def test_rejects_xml_that_is_not_an_electronic_document(self) -> None:
        context = ProcessContext({"order.xml": Samples.invoice_xml(root="Order")})
        assert context.service.execute(EMAIL_KEY).rejected == 1

    def test_refuses_keys_outside_emails(self) -> None:
        with pytest.raises(InvalidStorageKeyError):
            ProcessContext({}).service.execute("xml/inbox/m1.eml")

    def test_storage_failures_propagate_to_be_retried(self) -> None:
        context = ProcessContext({"fe.xml": Samples.invoice_xml()}, fail_on_put=True)
        with pytest.raises(InfrastructureError):
            context.service.execute(EMAIL_KEY)
        assert context.mails.saved == []
