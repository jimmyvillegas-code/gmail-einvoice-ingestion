"""In-memory implementations of the ports."""

from collections.abc import Iterator

from invoice_ingestion.domain.entities import ElectronicDocument, MailRecord, Occurrence, SyncCursor
from invoice_ingestion.domain.exceptions import InfrastructureError
from invoice_ingestion.domain.value_objects import DocumentId


class InMemoryObjectStore:
    def __init__(self, fail_on_put: bool = False) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail_on_put = fail_on_put

    def exists(self, key: str) -> bool:
        return key in self.objects

    def get(self, key: str) -> bytes:
        return self.objects[key]

    def put(self, key: str, body: bytes, content_type: str = "application/octet-stream") -> None:
        if self.fail_on_put:
            raise InfrastructureError(f"put {key}")
        self.objects[key] = body

    def keys_with(self, prefix: str) -> list[str]:
        return sorted(key for key in self.objects if key.startswith(prefix))


class InMemoryDocumentRepository:
    def __init__(self) -> None:
        self.documents: dict[str, tuple[ElectronicDocument, str]] = {}

    def add_if_absent(self, document: ElectronicDocument, xml_location: str) -> bool:
        key = str(document.id)
        if key in self.documents:
            return False
        self.documents[key] = (document, xml_location)
        return True

    def exists(self, document_id: DocumentId) -> bool:
        return str(document_id) in self.documents


class InMemoryOccurrenceRepository:
    def __init__(self) -> None:
        self.occurrences: dict[str, Occurrence] = {}

    def add_if_absent(self, occurrence: Occurrence) -> bool:
        if occurrence.id in self.occurrences:
            return False
        self.occurrences[occurrence.id] = occurrence
        return True


class InMemoryMailRepository:
    def __init__(self) -> None:
        self.downloaded: list[MailRecord] = []
        self.saved: list[MailRecord] = []

    def register_download(self, record: MailRecord) -> None:
        self.downloaded.append(record)

    def save(self, record: MailRecord) -> None:
        self.saved.append(record)


class InMemorySyncCursorRepository:
    def __init__(self, cursor: SyncCursor | None = None) -> None:
        self.cursor = cursor

    def get(self, mailbox: str) -> SyncCursor | None:
        return self.cursor

    def save(self, cursor: SyncCursor) -> None:
        self.cursor = cursor


class FakeMailSource:
    def __init__(self, messages: dict[str, bytes]) -> None:
        self.messages = messages
        self.queries: list[str] = []

    def list_message_ids(self, query: str) -> Iterator[str]:
        self.queries.append(query)
        yield from self.messages

    def fetch_raw(self, message_id: str) -> bytes:
        return self.messages[message_id]


class FixedClock:
    def __init__(self, epoch: int = 1_764_547_200) -> None:
        self.epoch = epoch

    def now_epoch(self) -> int:
        return self.epoch

    def now_iso(self) -> str:
        return "2026-12-01T00:00:00+00:00"


class FakeBudget:
    def __init__(self, remaining: list[int]) -> None:
        self.remaining = remaining

    def remaining_ms(self) -> int:
        return self.remaining.pop(0) if len(self.remaining) > 1 else self.remaining[0]
