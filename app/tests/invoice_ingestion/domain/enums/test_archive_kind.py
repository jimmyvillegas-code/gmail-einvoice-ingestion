from invoice_ingestion.domain.enums import ArchiveKind


class TestArchiveKind:
    def test_only_compressed_formats_are_archives(self) -> None:
        assert ArchiveKind.SEVEN_ZIP.is_archive
        assert not ArchiveKind.XML.is_archive
