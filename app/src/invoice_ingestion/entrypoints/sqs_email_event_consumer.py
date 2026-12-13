"""Processes an SQS batch of S3 notifications and reports only the transient failures."""

import logging
from typing import Any

from invoice_ingestion.adapters import SqsEmailEventReader
from invoice_ingestion.domain.exceptions import InfrastructureError, InvalidStorageKeyError
from invoice_ingestion.domain.services import ProcessEmailService

logger = logging.getLogger(__name__)


class SqsEmailEventConsumer:
    def __init__(self, service: ProcessEmailService, reader: SqsEmailEventReader) -> None:
        self._service = service
        self._reader = reader

    def consume(self, event: dict[str, Any]) -> dict[str, Any]:
        failures: list[dict[str, str]] = []
        for record in event.get("Records", []):
            try:
                self._consume_record(record)
            except InfrastructureError:
                logger.exception("Transient failure; message %s will be retried", record.get("messageId"))
                failures.append({"itemIdentifier": record["messageId"]})
        return {"batchItemFailures": failures}

    def _consume_record(self, record: dict[str, Any]) -> None:
        for key in self._reader.email_keys(record):
            try:
                self._service.execute(key)
            except InvalidStorageKeyError:
                logger.warning("Object outside emails/ ignored: %s", key)
