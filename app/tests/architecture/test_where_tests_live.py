"""One test tree that mirrors the source tree."""

from tests.architecture.source_tree import APP_ROOT, PACKAGE_ROOT, TESTS_ROOT

SUPPORT_FOLDERS = {"architecture", "emulator", "support"}
ENVIRONMENT_FOLDERS = {".venv", "venv"}


class TestWhereTestsLive:
    def test_no_tests_outside_the_tests_tree(self) -> None:
        stray = [
            path
            for path in APP_ROOT.rglob("test_*.py")
            if TESTS_ROOT not in path.parents and not ENVIRONMENT_FOLDERS & set(path.relative_to(APP_ROOT).parts)
        ]
        assert stray == []

    def test_every_test_folder_mirrors_a_source_folder(self) -> None:
        mirror_root = TESTS_ROOT / "invoice_ingestion"
        orphans = [
            path.relative_to(TESTS_ROOT)
            for path in mirror_root.rglob("*")
            if path.is_dir() and path.name != "__pycache__"
            if not (PACKAGE_ROOT / path.relative_to(mirror_root)).is_dir()
        ]
        assert orphans == []

    def test_every_test_file_has_a_source_twin(self) -> None:
        mirror_root = TESTS_ROOT / "invoice_ingestion"
        orphans = [
            path.relative_to(TESTS_ROOT)
            for path in mirror_root.rglob("test_*.py")
            if not (PACKAGE_ROOT / path.relative_to(mirror_root).parent / path.name.removeprefix("test_")).is_file()
        ]
        assert orphans == []

    def test_only_support_folders_sit_beside_the_mirror(self) -> None:
        folders = {path.name for path in TESTS_ROOT.iterdir() if path.is_dir() and path.name != "__pycache__"}
        assert folders - SUPPORT_FOLDERS == {"invoice_ingestion"}
