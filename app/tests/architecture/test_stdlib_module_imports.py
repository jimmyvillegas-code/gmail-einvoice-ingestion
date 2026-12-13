"""datetime, decimal and json are imported as modules."""

import ast

from tests.architecture.source_tree import PACKAGE_ROOT, TESTS_ROOT

BANNED_FROM = ("datetime", "decimal", "json")


class TestStdlibModuleImports:
    def test_no_names_imported_from_banned_modules(self) -> None:
        violations = [
            f"{path.name}:{node.lineno}"
            for path in sorted([*PACKAGE_ROOT.rglob("*.py"), *TESTS_ROOT.rglob("*.py")])
            for node in ast.walk(ast.parse(path.read_text()))
            if isinstance(node, ast.ImportFrom) and node.module in BANNED_FROM
        ]
        assert violations == []
