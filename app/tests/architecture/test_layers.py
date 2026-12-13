"""The domain knows nothing about AWS, Gmail, libraries or the outer layers."""

from tests.architecture.source_tree import SourceTree

FORBIDDEN_IN_DOMAIN = (
    "boto3",
    "botocore",
    "google",
    "googleapiclient",
    "libarchive",
    "defusedxml",
    "invoice_ingestion.adapters",
    "invoice_ingestion.repositories",
    "invoice_ingestion.entrypoints",
    "invoice_ingestion.config",
    "invoice_ingestion.container",
)
FORBIDDEN_IN_PORTS = FORBIDDEN_IN_DOMAIN + ("invoice_ingestion.domain.services",)


class TestLayers:
    def test_domain_does_not_import_infrastructure(self) -> None:
        violations = [
            f"{module.name} -> {imported}"
            for module in SourceTree.modules()
            if module.name.startswith("invoice_ingestion.domain")
            for imported in module.imported_modules()
            if imported.startswith(FORBIDDEN_IN_DOMAIN)
        ]
        assert violations == []

    def test_ports_only_speak_the_domain_language(self) -> None:
        violations = [
            f"{module.name} -> {imported}"
            for module in SourceTree.modules()
            if module.name.startswith("invoice_ingestion.ports")
            for imported in module.imported_modules()
            if imported.startswith(FORBIDDEN_IN_PORTS)
        ]
        assert violations == []
