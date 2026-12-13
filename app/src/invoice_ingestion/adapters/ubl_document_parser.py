"""DocumentParser for UBL 2.1 (DIAN), protected against XXE."""

import datetime
from collections.abc import Callable
from typing import TypeVar
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as SafeElementTree

from invoice_ingestion.domain.entities import ElectronicDocument, ParsedXml
from invoice_ingestion.domain.enums import DocumentType
from invoice_ingestion.domain.exceptions import InvalidDocumentError, InvalidValueError
from invoice_ingestion.domain.value_objects import Cufe, Money, Nit

T = TypeVar("T")


class UblDocumentParser:
    _ATTACHED_DOCUMENT = "AttachedDocument"
    _APPLICATION_RESPONSE = "ApplicationResponse"

    def parse(self, xml: bytes) -> ParsedXml:
        root = self._load(xml)
        name = self._local_name(root.tag)
        if name == self._ATTACHED_DOCUMENT:
            return self._parse_attached(root)
        if name == self._APPLICATION_RESPONSE:
            return ParsedXml(evidence=[xml])
        doc_type = DocumentType.from_ubl_root(name)
        if doc_type is None:
            raise InvalidDocumentError(f"unsupported root element: {name}")
        return ParsedXml(documents=[self._to_document(root, doc_type, xml)])

    @staticmethod
    def _load(xml: bytes) -> Element:
        try:
            root: Element = SafeElementTree.fromstring(
                xml,
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            )
        except Exception as error:
            raise InvalidDocumentError(f"invalid or unsafe XML: {error}") from error
        return root

    def _to_document(self, root: Element, doc_type: DocumentType, xml: bytes) -> ElectronicDocument:
        currency = self._text(root, "./{*}DocumentCurrencyCode")
        monetary = "RequestedMonetaryTotal" if doc_type is DocumentType.DEBIT_NOTE else "LegalMonetaryTotal"
        payable = self._text(root, f"./{{*}}{monetary}/{{*}}PayableAmount")
        issue_date = self._text(root, "./{*}IssueDate")
        return ElectronicDocument(
            doc_type=doc_type,
            number=self._text(root, "./{*}ID"),
            cufe=self._safe(Cufe, self._text(root, "./{*}UUID")),
            issue_date=datetime.date.fromisoformat(issue_date) if issue_date else None,
            supplier=self._safe(Nit, self._party_nit(root, "AccountingSupplierParty")),
            customer=self._safe(Nit, self._party_nit(root, "AccountingCustomerParty")),
            currency=currency,
            payable_amount=Money.parse(payable, currency) if payable else None,
            tax_amount=self._tax_total(root, currency),
            xml=xml,
        )

    def _tax_total(self, root: Element, currency: str | None) -> Money | None:
        total: Money | None = None
        for tax in root.findall("./{*}TaxTotal/{*}TaxAmount"):
            if tax.text:
                amount = Money.parse(tax.text, currency)
                total = amount if total is None else total + amount
        return total

    def _party_nit(self, root: Element, party: str) -> str | None:
        return self._text(root, f"./{{*}}{party}/{{*}}Party/{{*}}PartyTaxScheme/{{*}}CompanyID")

    def _parse_attached(self, root: Element) -> ParsedXml:
        """The invoice and its ApplicationResponse are embedded as XML in CDATA."""
        result = ParsedXml()
        for node in root.iter():
            if self._local_name(node.tag) != "Description" or not node.text or "<" not in node.text:
                continue
            try:
                inner = self.parse(node.text.strip().encode("utf-8"))
            except InvalidDocumentError:
                continue
            result.documents.extend(inner.documents)
            result.evidence.extend(inner.evidence)
        if not result.documents:
            raise InvalidDocumentError("AttachedDocument without an embedded invoice")
        return result

    @staticmethod
    def _local_name(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    @staticmethod
    def _text(node: Element, path: str) -> str | None:
        found = node.find(path)
        if found is None or found.text is None:
            return None
        return found.text.strip() or None

    @staticmethod
    def _safe(factory: Callable[[str], T], value: str | None) -> T | None:
        if value is None:
            return None
        try:
            return factory(value)
        except InvalidValueError:
            return None
