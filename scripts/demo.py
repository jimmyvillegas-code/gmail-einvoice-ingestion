"""Live demo: runs the Gmail collector, follows the processor logs and lists the registered invoices."""

import argparse
import datetime
import json
import sys
import time
from typing import Any

import boto3

POLL_SECONDS = 3
WAIT_SECONDS = 90


class LiveDemo:
    def __init__(self, collector: str, processor: str, table: str) -> None:
        self._lambda = boto3.client("lambda")
        self._logs = boto3.client("logs")
        self._table: Any = boto3.resource("dynamodb").Table(table)
        self._collector = collector
        self._log_group = f"/aws/lambda/{processor}"

    def run(self) -> int:
        started = datetime.datetime.now(datetime.timezone.utc)
        print("\n== 1. Collector: reading Gmail ==")
        result = self._invoke_collector()
        print(json.dumps(result))
        saved = int(result.get("saved", 0))
        if saved:
            print(f"\n== 2. Processor: waiting for {saved} e-mail(s) (S3 -> SQS -> Lambda) ==")
            self._follow_processor(started, saved)
        else:
            print("\nNo new e-mails in Gmail. Send an invoice and run make demo again.")
        print("\n== 3. Invoices registered in DynamoDB ==")
        self._print_invoices(started)
        return 0

    def _invoke_collector(self) -> dict[str, Any]:
        response = self._lambda.invoke(FunctionName=self._collector, Payload=b"{}")
        payload: dict[str, Any] = json.loads(response["Payload"].read())
        if "FunctionError" in response:
            print(f"Collector failed: {payload}")
            sys.exit(1)
        return payload

    def _follow_processor(self, started: datetime.datetime, expected: int) -> None:
        seen: set[str] = set()
        deadline = time.monotonic() + WAIT_SECONDS
        while time.monotonic() < deadline and len(seen) < expected:
            events = self._logs.filter_log_events(
                logGroupName=self._log_group,
                startTime=int(started.timestamp() * 1_000),
                filterPattern='"processed: ProcessingSummary"',
            )["events"]
            for event in events:
                if event["eventId"] not in seen:
                    seen.add(event["eventId"])
                    print(event["message"].split("\t")[-1].strip())
            time.sleep(POLL_SECONDS)
        if len(seen) < expected:
            print(f"Only {len(seen)} of {expected} processed after {WAIT_SECONDS} s; check make logs-processor.")

    def _print_invoices(self, started: datetime.datetime) -> None:
        items = self._scan_documents()
        items.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        print(f"{'':2}{'TYPE':<12}{'NUMBER':<16}{'DATE':<12}{'SUPPLIER NIT':<14}{'TAX':>14}{'TOTAL':>16}")
        for item in items:
            is_new = item.get("created_at", "") >= started.isoformat(timespec="seconds")
            print(
                f"{'* ' if is_new else '  '}{item.get('doc_type', ''):<12}{item.get('number', ''):<16}"
                f"{item.get('issue_date', ''):<12}{item.get('supplier_nit', ''):<14}"
                f"{item.get('tax_amount', ''):>14}{item.get('payable_amount', ''):>16}"
            )
        print("\n* = registered in this run")

    def _scan_documents(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        arguments: dict[str, Any] = {
            "FilterExpression": "begins_with(pk, :doc)",
            "ExpressionAttributeValues": {":doc": "DOC#"},
        }
        while True:
            page = self._table.scan(**arguments)
            items.extend(item for item in page["Items"] if not str(item.get("uuid", "")).startswith("smoke-"))
            if "LastEvaluatedKey" not in page:
                return items
            arguments["ExclusiveStartKey"] = page["LastEvaluatedKey"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collector", required=True)
    parser.add_argument("--processor", required=True)
    parser.add_argument("--table", required=True)
    arguments = parser.parse_args()
    demo = LiveDemo(collector=arguments.collector, processor=arguments.processor, table=arguments.table)
    sys.exit(demo.run())
