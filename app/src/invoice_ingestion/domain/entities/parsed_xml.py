"""Documents and evidence obtained from parsing an XML file."""

import dataclasses

from invoice_ingestion.domain.entities import ElectronicDocument


@dataclasses.dataclass(slots=True)
class ParsedXml:
    documents: list[ElectronicDocument] = dataclasses.field(default_factory=list)
    evidence: list[bytes] = dataclasses.field(default_factory=list)
