"""Result of extracting the XML files from an attachment."""

import dataclasses

from invoice_ingestion.domain.value_objects import Rejection


@dataclasses.dataclass(frozen=True, slots=True)
class ExtractedFile:
    path: str
    data: bytes


@dataclasses.dataclass(slots=True)
class ExtractionResult:
    xml_files: list[ExtractedFile] = dataclasses.field(default_factory=list)
    rejections: list[Rejection] = dataclasses.field(default_factory=list)
