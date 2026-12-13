"""No module-level functions: every rule belongs to a class."""

import ast

from tests.architecture.source_tree import SourceTree

LAMBDA_HANDLERS = {
    ("invoice_ingestion.entrypoints.lambda_collector", "collector_handler"),
    ("invoice_ingestion.entrypoints.lambda_processor", "processor_handler"),
}


class TestLogicLivesInClasses:
    def test_only_lambda_handlers_are_module_functions(self) -> None:
        functions = {
            (module.name, node.name)
            for module in SourceTree.modules()
            for node in module.tree.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        }
        assert functions == LAMBDA_HANDLERS
