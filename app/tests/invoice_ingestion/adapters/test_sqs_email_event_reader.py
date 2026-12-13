import json

from invoice_ingestion.adapters import SqsEmailEventReader


def sqs_record(bucket: str, key: str) -> dict[str, str]:
    body = {"Records": [{"s3": {"bucket": {"name": bucket}, "object": {"key": key}}}]}
    return {"messageId": "1", "body": json.dumps(body)}


class TestSqsEmailEventReader:
    def test_decodes_the_url_encoded_key(self) -> None:
        assert SqsEmailEventReader("b").email_keys(sqs_record("b", "emails/inbox/m+1%3D.eml")) == [
            "emails/inbox/m 1=.eml",
        ]

    def test_ignores_events_from_another_bucket(self) -> None:
        assert SqsEmailEventReader("b").email_keys(sqs_record("other", "emails/inbox/m1.eml")) == []

    def test_s3_test_events_have_no_keys(self) -> None:
        assert SqsEmailEventReader("b").email_keys({"messageId": "1", "body": '{"Event": "s3:TestEvent"}'}) == []
