"""Every quantity from 1,000 up is written with digit separators."""

import ast
import io
import pathlib
import tokenize

from tests.architecture.source_tree import PACKAGE_ROOT, TESTS_ROOT

THRESHOLD = 1_000


class TestDigitSeparators:
    def test_numeric_literals(self) -> None:
        violations = []
        for path in self._files():
            for token in tokenize.generate_tokens(io.StringIO(path.read_text()).readline):
                if token.type == tokenize.NUMBER and self._needs_separator(token.string):
                    violations.append(f"{path.name}:{token.start[0]} {token.string}")
        assert violations == []

    def test_strings_passed_to_decimal(self) -> None:
        violations = []
        for path in self._files():
            for node in ast.walk(ast.parse(path.read_text())):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "Decimal"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and self._needs_separator(node.args[0].value)
                ):
                    violations.append(f"{path.name}:{node.lineno} {node.args[0].value}")
        assert violations == []

    @staticmethod
    def _files() -> list[pathlib.Path]:
        return sorted([*PACKAGE_ROOT.rglob("*.py"), *TESTS_ROOT.rglob("*.py")])

    @staticmethod
    def _needs_separator(literal: str) -> bool:
        if "_" in literal or literal.lower().startswith(("0x", "0o", "0b")) or "e" in literal.lower():
            return False
        integer_part = literal.split(".")[0].lstrip("-")
        return integer_part.isdigit() and int(integer_part) >= THRESHOLD
