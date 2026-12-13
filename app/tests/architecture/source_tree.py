"""Reads the source tree once so every architecture test walks the same files."""

import ast
import dataclasses
import pathlib

APP_ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE_ROOT = APP_ROOT / "src"
PACKAGE_ROOT = SOURCE_ROOT / "invoice_ingestion"
TESTS_ROOT = APP_ROOT / "tests"


@dataclasses.dataclass(frozen=True)
class SourceModule:
    path: pathlib.Path
    name: str
    tree: ast.Module

    @property
    def is_package_init(self) -> bool:
        return self.path.name == "__init__.py"

    def imported_modules(self) -> list[str]:
        names: list[str] = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
            elif isinstance(node, ast.Import):
                names.extend(alias.name for alias in node.names)
        return names


class SourceTree:
    @staticmethod
    def modules(root: pathlib.Path = PACKAGE_ROOT) -> list[SourceModule]:
        modules = []
        for path in sorted(root.rglob("*.py")):
            parts = path.relative_to(SOURCE_ROOT).with_suffix("").parts
            name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
            modules.append(SourceModule(path, name, ast.parse(path.read_text(), str(path))))
        return modules

    @staticmethod
    def packages() -> list[str]:
        return [module.name for module in SourceTree.modules() if module.is_package_init]
