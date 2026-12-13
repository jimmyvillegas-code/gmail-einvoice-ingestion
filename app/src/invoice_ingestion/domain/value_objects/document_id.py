"""Document identity: hash of type + supplier NIT + CUFE."""

import dataclasses
import hashlib

from invoice_ingestion.domain.enums import DocumentType
from invoice_ingestion.domain.value_objects import Cufe, Nit


@dataclasses.dataclass(frozen=True, slots=True)
class DocumentId:
    value: str

    @classmethod
    def from_identity(cls, doc_type: DocumentType, supplier: Nit | None, cufe: Cufe) -> "DocumentId":
        raw = f"{doc_type.value}|{supplier or ''}|{cufe}".encode()
        return cls(hashlib.sha256(raw).hexdigest())

    def __str__(self) -> str:
        return self.value
