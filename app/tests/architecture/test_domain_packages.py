"""Every family is a package that re-exports its files; consumers import from the package."""

import ast
import subprocess
import sys

import pytest

from tests.architecture.source_tree import SOURCE_ROOT, SourceTree


class TestDomainPackages:
    def test_no_loose_module_next_to_the_packages(self) -> None:
        allowed = {"invoice_ingestion.container"}
        loose = [
            module.name
            for module in SourceTree.modules()
            if not module.is_package_init and module.name.count(".") == 1 and module.name not in allowed
        ]
        assert loose == []

    @pytest.mark.parametrize("package", SourceTree.packages())
    def test_all_lists_every_public_name(self, package: str) -> None:
        init = next(module for module in SourceTree.modules() if module.is_package_init and module.name == package)
        imported = {
            alias.asname or alias.name
            for node in init.tree.body
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        declared = self._declared_all(init.tree)
        assert sorted(declared) == sorted(imported)

    def test_exported_names_do_not_collide(self) -> None:
        names = [
            name
            for module in SourceTree.modules()
            if module.is_package_init
            for name in self._declared_all(module.tree)
        ]
        assert len(names) == len(set(names))

    def test_files_are_imported_only_through_their_package(self) -> None:
        file_modules = {
            module.name for module in SourceTree.modules() if not module.is_package_init and module.name.count(".") > 1
        }
        violations = [
            f"{module.name} -> {imported}"
            for module in SourceTree.modules()
            if not module.is_package_init
            for imported in module.imported_modules()
            if imported in file_modules
        ]
        assert violations == []

    @pytest.mark.parametrize("package", SourceTree.packages())
    def test_package_imports_in_a_clean_interpreter(self, package: str) -> None:
        completed = subprocess.run(
            [sys.executable, "-c", f"import {package}"],
            cwd=SOURCE_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr

    @staticmethod
    def _declared_all(tree: ast.Module) -> list[str]:
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets
            ):
                return [ast.literal_eval(element) for element in node.value.elts]  # type: ignore[attr-defined]
        return []
