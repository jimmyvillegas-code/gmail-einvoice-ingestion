"""Hand-written raw inputs: UBL documents, archives and MIME messages."""

import io
import zipfile
from email.message import EmailMessage

import libarchive


class Samples:
    @staticmethod
    def invoice_xml(
        cufe: str | None = "cufe-001",
        number: str = "FE-1",
        supplier: str = "900.123.456",
        root: str = "Invoice",
    ) -> bytes:
        uuid = f"<cbc:UUID>{cufe}</cbc:UUID>" if cufe is not None else ""
        monetary = "RequestedMonetaryTotal" if root == "DebitNote" else "LegalMonetaryTotal"
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<{root} xmlns="urn:oasis:names:specification:ubl:schema:xsd:{root}-2"
  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:ID>{number}</cbc:ID>
  {uuid}
  <cbc:IssueDate>2026-11-30</cbc:IssueDate>
  <cbc:DocumentCurrencyCode>COP</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty><cac:Party><cac:PartyTaxScheme>
    <cbc:CompanyID>{supplier}</cbc:CompanyID>
  </cac:PartyTaxScheme></cac:Party></cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty><cac:Party><cac:PartyTaxScheme>
    <cbc:CompanyID>800999888</cbc:CompanyID>
  </cac:PartyTaxScheme></cac:Party></cac:AccountingCustomerParty>
  <cac:TaxTotal><cbc:TaxAmount currencyID="COP">19000.00</cbc:TaxAmount></cac:TaxTotal>
  <cac:TaxTotal><cbc:TaxAmount currencyID="COP">1000.00</cbc:TaxAmount></cac:TaxTotal>
  <cac:{monetary}><cbc:PayableAmount currencyID="COP">120000.00</cbc:PayableAmount></cac:{monetary}>
</{root}>""".encode()

    @staticmethod
    def application_response_xml() -> bytes:
        return b"""<ApplicationResponse xmlns="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2">
  <ID>AR-1</ID></ApplicationResponse>"""

    @staticmethod
    def attached_document_xml(*inner: bytes) -> bytes:
        descriptions = "".join(
            f"<cac:Attachment><cac:ExternalReference><cbc:Description><![CDATA[{xml.decode()}]]>"
            "</cbc:Description></cac:ExternalReference></cac:Attachment>"
            for xml in inner
        )
        return f"""<AttachedDocument xmlns="urn:oasis:names:specification:ubl:schema:xsd:AttachedDocument-2"
  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  {descriptions}
</AttachedDocument>""".encode()

    @staticmethod
    def zip_archive(files: dict[str, bytes]) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        return buffer.getvalue()

    @staticmethod
    def seven_zip_archive(files: dict[str, bytes]) -> bytes:
        buffer = bytearray()

        def write(chunk: bytes) -> int:
            buffer.extend(chunk)
            return len(chunk)

        with libarchive.custom_writer(write, "7zip") as archive:
            for name, data in files.items():
                archive.add_file_from_memory(name, len(data), data)
        return bytes(buffer)

    @staticmethod
    def email(attachments: dict[str, bytes]) -> bytes:
        message = EmailMessage()
        message["From"] = "supplier@example.com"
        message["To"] = "invoices@example.com"
        message["Subject"] = "Electronic invoice"
        message.set_content("Attached invoice.")
        for filename, data in attachments.items():
            message.add_attachment(data, maintype="application", subtype="octet-stream", filename=filename)
        return message.as_bytes()
