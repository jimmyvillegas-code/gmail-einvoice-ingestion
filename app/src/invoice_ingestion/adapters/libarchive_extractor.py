"""ArchiveExtractor based on libarchive: ZIP, RAR4/RAR5 and 7z with safety limits."""

import dataclasses

import libarchive

from invoice_ingestion.domain.constants import MAX_DEPTH, MAX_ENTRIES, MAX_ENTRY_BYTES, MAX_TOTAL_BYTES
from invoice_ingestion.domain.entities import ExtractedFile, ExtractionResult
from invoice_ingestion.domain.enums import ArchiveKind
from invoice_ingestion.domain.value_objects import Rejection


class ExtractionLimitExceeded(Exception):
    """The archive exceeds the global size or entry limits."""


@dataclasses.dataclass(slots=True)
class ExtractionBudget:
    remaining_bytes: int = MAX_TOTAL_BYTES
    remaining_entries: int = MAX_ENTRIES


class LibarchiveExtractor:
    _SIGNATURES: tuple[tuple[bytes, ArchiveKind], ...] = (
        (b"PK\x03\x04", ArchiveKind.ZIP),
        (b"PK\x05\x06", ArchiveKind.ZIP),
        (b"Rar!\x1a\x07\x00", ArchiveKind.RAR),
        (b"Rar!\x1a\x07\x01\x00", ArchiveKind.RAR),
        (b"7z\xbc\xaf\x27\x1c", ArchiveKind.SEVEN_ZIP),
    )

    @classmethod
    def detect_kind(cls, data: bytes) -> ArchiveKind:
        for signature, kind in cls._SIGNATURES:
            if data.startswith(signature):
                return kind
        if data.lstrip(b"\xef\xbb\xbf \t\r\n")[:1] == b"<":
            return ArchiveKind.XML
        return ArchiveKind.OTHER

    def extract(self, filename: str, data: bytes) -> ExtractionResult:
        result = ExtractionResult()
        try:
            self._walk(filename, data, 0, result, ExtractionBudget())
        except ExtractionLimitExceeded as error:
            result.rejections.append(Rejection(filename, str(error)))
        return result

    def _walk(self, path: str, data: bytes, depth: int, result: ExtractionResult, budget: ExtractionBudget) -> None:
        kind = self.detect_kind(data)
        if kind is ArchiveKind.XML:
            result.xml_files.append(ExtractedFile(path, data))
            return
        if not kind.is_archive:
            return
        if depth >= MAX_DEPTH:
            result.rejections.append(Rejection(path, "maximum archive nesting depth exceeded"))
            return
        try:
            with libarchive.memory_reader(data) as archive:
                for entry in archive:
                    self._read_entry(path, entry, depth, result, budget)
        except libarchive.ArchiveError as error:
            result.rejections.append(Rejection(path, f"invalid or encrypted archive: {error}"))

    def _read_entry(
        self,
        path: str,
        entry: libarchive.ArchiveEntry,
        depth: int,
        result: ExtractionResult,
        budget: ExtractionBudget,
    ) -> None:
        name = entry.pathname or ""
        child = f"{path}/{name}"
        if entry.isdir:
            return
        if entry.issym or entry.islnk or self._is_unsafe_path(name):
            result.rejections.append(Rejection(child, "path or link not allowed"))
            return
        budget.remaining_entries -= 1
        if budget.remaining_entries < 0:
            raise ExtractionLimitExceeded("too many entries in the archive")
        if (entry.size or 0) > MAX_ENTRY_BYTES:
            result.rejections.append(Rejection(child, "entry too large"))
            return
        content = bytearray()
        for block in entry.get_blocks():
            content.extend(block)
            if len(content) > MAX_ENTRY_BYTES:
                result.rejections.append(Rejection(child, "entry too large"))
                return
        budget.remaining_bytes -= len(content)
        if budget.remaining_bytes < 0:
            raise ExtractionLimitExceeded("total uncompressed size exceeded")
        self._walk(child, bytes(content), depth + 1, result, budget)

    @staticmethod
    def _is_unsafe_path(name: str) -> bool:
        parts = name.replace("\\", "/").split("/")
        return name.startswith(("/", "\\")) or ".." in parts or ":" in parts[0]
