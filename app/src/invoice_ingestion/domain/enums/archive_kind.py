"""Content types an attachment may have, detected by their binary signature."""

import enum


class ArchiveKind(enum.StrEnum):
    ZIP = "ZIP"
    RAR = "RAR"
    SEVEN_ZIP = "7Z"
    XML = "XML"
    OTHER = "OTHER"

    @property
    def is_archive(self) -> bool:
        return self in (ArchiveKind.ZIP, ArchiveKind.RAR, ArchiveKind.SEVEN_ZIP)
