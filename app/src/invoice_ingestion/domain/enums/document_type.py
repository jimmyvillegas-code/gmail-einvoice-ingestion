"""Supported electronic document types (UBL 2.1 - DIAN)."""

import enum


class DocumentType(enum.StrEnum):
    INVOICE = "INVOICE"
    CREDIT_NOTE = "CREDIT_NOTE"
    DEBIT_NOTE = "DEBIT_NOTE"

    @classmethod
    def from_ubl_root(cls, root_name: str) -> "DocumentType | None":
        roots = {"Invoice": cls.INVOICE, "CreditNote": cls.CREDIT_NOTE, "DebitNote": cls.DEBIT_NOTE}
        return roots.get(root_name)
