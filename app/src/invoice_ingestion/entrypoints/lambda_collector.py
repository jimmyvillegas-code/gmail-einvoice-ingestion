"""Lambda invoked by EventBridge Scheduler."""

import dataclasses
import logging
from typing import Any

from invoice_ingestion.adapters import LambdaExecutionBudget
from invoice_ingestion.container import Container

logging.getLogger().setLevel(logging.INFO)


def collector_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    service = Container.collect_emails_service()
    result = service.execute(budget=LambdaExecutionBudget(context))

    return dataclasses.asdict(result)
