"""Electronic invoice, credit note or debit note."""

import dataclasses
import datetime

from invoice_ingestion.domain.enums import DianStatus, DocumentType
from invoice_ingestion.domain.exceptions import MissingCufeError
from invoice_ingestion.domain.value_objects import Cufe, DocumentId, Money, Nit


@dataclasses.dataclass(frozen=True, slots=True)
class ElectronicDocument:
    doc_type: DocumentType
    number: str | None
    cufe: Cufe | None
    issue_date: datetime.date | None
    supplier: Nit | None
    customer: Nit | None
    currency: str | None
    payable_amount: Money | None
    tax_amount: Money | None
    xml: bytes
    dian_status: DianStatus = DianStatus.NOT_VERIFIED

    @property
    def id(self) -> DocumentId:
        if self.cufe is None:
            raise MissingCufeError(f"{self.doc_type.value} {self.number or ''} has no CUFE/CUDE")
        return DocumentId.from_identity(self.doc_type, self.supplier, self.cufe)

    @property
    def is_identifiable(self) -> bool:
        return self.cufe is not None
