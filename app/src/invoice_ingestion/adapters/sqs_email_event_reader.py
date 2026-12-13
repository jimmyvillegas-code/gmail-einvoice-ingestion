"""Reads the e-mail object keys from S3 notifications delivered by SQS."""

import json
import logging
from typing import Any
from urllib.parse import unquote_plus

logger = logging.getLogger(__name__)


class SqsEmailEventReader:
    def __init__(self, bucket: str) -> None:
        self._bucket = bucket

    def email_keys(self, record: dict[str, Any]) -> list[str]:
        s3_event = json.loads(record["body"])
        keys: list[str] = []
        for s3_record in s3_event.get("Records", []):
            record_bucket = s3_record["s3"]["bucket"]["name"]
            if record_bucket != self._bucket:
                logger.warning("Event from another bucket ignored: %s", record_bucket)
                continue
            keys.append(unquote_plus(s3_record["s3"]["object"]["key"]))
        return keys
