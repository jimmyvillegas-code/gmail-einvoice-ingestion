"""Processes a stored e-mail and registers its electronic documents."""

import hashlib
import json
import logging

from invoice_ingestion.domain.entities import Attachment, ExtractedFile, MailRecord
from invoice_ingestion.domain.exceptions import InvalidDocumentError, MissingCufeError
from invoice_ingestion.domain.services import DocumentRegistrationService, StorageKeyService
from invoice_ingestion.domain.value_objects import MailId, ProcessingSummary, Rejection
from invoice_ingestion.ports import ArchiveExtractor, AttachmentReader, DocumentParser, MailRepository, ObjectStore

logger = logging.getLogger(__name__)


class ProcessEmailService:
    def __init__(
        self,
        *,
        store: ObjectStore,
        reader: AttachmentReader,
        extractor: ArchiveExtractor,
        parser: DocumentParser,
        registration: DocumentRegistrationService,
        mails: MailRepository,
    ) -> None:
        self._store = store
        self._reader = reader
        self._extractor = extractor
        self._parser = parser
        self._registration = registration
        self._mails = mails

    def execute(self, email_key: str) -> ProcessingSummary:
        """Raises InvalidStorageKeyError for non e-mail keys and InfrastructureError when a dependency fails."""
        mail_id = StorageKeyService.parse_email_key(email_key)
        summary = ProcessingSummary()
        for attachment in self._reader.read(self._store.get(email_key)):
            self._process_attachment(mail_id, attachment, summary)
        record = MailRecord(mail_id, email_key)
        record.mark_processed(summary)
        self._mails.save(record)
        logger.info("E-mail %s processed: %s", mail_id.message_id, summary)
        return summary

    def _process_attachment(self, mail_id: MailId, attachment: Attachment, summary: ProcessingSummary) -> None:
        key = StorageKeyService.attachment_key(mail_id, attachment.fingerprint, attachment.filename)
        self._store.put(key, attachment.data)
        extraction = self._extractor.extract(attachment.filename, attachment.data)
        for rejection in extraction.rejections:
            self._reject(mail_id, rejection, summary)
        for xml_file in extraction.xml_files:
            self._process_xml(mail_id, attachment, xml_file, summary)

    def _process_xml(
        self,
        mail_id: MailId,
        attachment: Attachment,
        xml_file: ExtractedFile,
        summary: ProcessingSummary,
    ) -> None:
        try:
            parsed = self._parser.parse(xml_file.data)
        except InvalidDocumentError as error:
            self._reject(mail_id, Rejection(xml_file.path, str(error)), summary)
            return
        for evidence in parsed.evidence:
            evidence_key = StorageKeyService.evidence_key(hashlib.sha256(evidence).hexdigest())
            self._store.put(evidence_key, evidence, "application/xml")
        for document in parsed.documents:
            if not document.is_identifiable:
                self._reject(mail_id, Rejection(xml_file.path, "document without UUID (CUFE/CUDE)"), summary)
                continue
            xml_key = StorageKeyService.document_xml_key(document)
            self._store.put(xml_key, document.xml, "application/xml")
            try:
                outcome = self._registration.register(
                    document,
                    mail_id,
                    attachment.fingerprint,
                    xml_file.path,
                    xml_key,
                )
            except MissingCufeError as error:
                self._reject(mail_id, Rejection(xml_file.path, str(error)), summary)
                continue
            summary.record(outcome)

    def _reject(self, mail_id: MailId, rejection: Rejection, summary: ProcessingSummary) -> None:
        summary.record_rejection()
        body = json.dumps({"source": rejection.source, "reason": rejection.reason}).encode()
        key = StorageKeyService.rejection_key(mail_id, hashlib.sha256(body).hexdigest())
        self._store.put(key, body, "application/json")
