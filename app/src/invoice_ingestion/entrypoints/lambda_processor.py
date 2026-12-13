"""Lambda that consumes the S3 events delivered by SQS."""

import logging
from typing import Any

from invoice_ingestion.adapters import SqsEmailEventReader
from invoice_ingestion.container import Container
from invoice_ingestion.entrypoints import SqsEmailEventConsumer

logging.getLogger().setLevel(logging.INFO)


def processor_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    consumer = SqsEmailEventConsumer(
        service=Container.process_email_service(),
        reader=SqsEmailEventReader(bucket=Container.settings().bucket_name),
    )
    response = consumer.consume(event=event)

    return response
