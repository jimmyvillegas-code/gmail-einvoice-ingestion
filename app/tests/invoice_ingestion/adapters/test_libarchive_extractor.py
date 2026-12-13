from invoice_ingestion.adapters import LibarchiveExtractor
from invoice_ingestion.domain.enums import ArchiveKind
from tests.support import Samples


class TestLibarchiveExtractor:
    def test_detects_the_kind_by_signature_not_by_extension(self) -> None:
        assert LibarchiveExtractor.detect_kind(Samples.zip_archive({"a": b"x"})) is ArchiveKind.ZIP
        assert LibarchiveExtractor.detect_kind(b"\xef\xbb\xbf <Invoice/>") is ArchiveKind.XML
        assert LibarchiveExtractor.detect_kind(b"%PDF-1.7") is ArchiveKind.OTHER

    def test_extracts_xml_from_nested_archives(self) -> None:
        inner = Samples.zip_archive({"fe.xml": Samples.invoice_xml(), "fe.pdf": b"%PDF"})
        result = LibarchiveExtractor().extract("outer.7z", Samples.seven_zip_archive({"inner.zip": inner}))
        assert [file.path for file in result.xml_files] == ["outer.7z/inner.zip/fe.xml"]
        assert result.rejections == []

    def test_rejects_paths_that_escape_the_archive(self) -> None:
        result = LibarchiveExtractor().extract("evil.zip", Samples.zip_archive({"../evil.xml": b"<x/>"}))
        assert result.xml_files == []
        assert result.rejections[0].reason == "path or link not allowed"

    def test_rejects_corrupt_archives(self) -> None:
        result = LibarchiveExtractor().extract("broken.zip", b"PK\x03\x04" + b"\x00" * 30)
        assert result.xml_files == []
        assert len(result.rejections) == 1
