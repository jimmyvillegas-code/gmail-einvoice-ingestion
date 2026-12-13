"""Entry points build the service in one statement and call it in another."""

import ast

from tests.architecture.source_tree import SourceTree

WIRED_SUFFIXES = ("Service", "Repository", "Adapter", "Consumer", "Reader")


class TestEntryPointsReadInSteps:
    def test_no_method_call_on_a_freshly_built_service(self) -> None:
        violations = []
        for module in SourceTree.modules():
            if not module.name.startswith("invoice_ingestion.entrypoints"):
                continue
            for node in ast.walk(module.tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Call)
                    and isinstance(node.func.value.func, ast.Name)
                    and node.func.value.func.id.endswith(WIRED_SUFFIXES)
                ):
                    violations.append(f"{module.name}:{node.lineno}")
        assert violations == []
