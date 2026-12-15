"""Generates diagrams from the real code and the deployed Pulumi stack (Graphviz required)."""

import argparse
import ast
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "app" / "src" / "invoice_ingestion"


class CodeLayerDiagram:
    """Package-level import graph of invoice_ingestion: shows the hexagonal dependency rule."""

    _LAYERS = {
        "entrypoints": ("Entry points", "#F4CCCC"),
        "container": ("Composition root", "#F4CCCC"),
        "config": ("Configuration", "#F4CCCC"),
        "adapters": ("Adapters", "#FCE5CD"),
        "repositories": ("Repositories", "#FCE5CD"),
        "ports": ("Ports", "#D9EAD3"),
        "domain": ("Domain", "#CFE2F3"),
    }

    def dot(self) -> str:
        edges: set[tuple[str, str]] = set()
        nodes: set[str] = set()
        for path in PACKAGE.rglob("*.py"):
            parts = path.relative_to(PACKAGE).with_suffix("").parts
            if parts in (("__init__",), ("domain", "__init__")):
                continue
            source = self._node(parts)
            nodes.add(source)
            for imported in self._imports(path):
                target = self._node(imported.split(".")[1:])
                if target != source:
                    edges.add((source, target))
        lines = [
            "digraph code {",
            "rankdir=TB; compound=true; fontname=Helvetica;",
            'node [shape=box, style="rounded,filled", fontname=Helvetica, fontsize=11];',
        ]
        for top, (title, color) in self._LAYERS.items():
            members = sorted(node for node in nodes if node.split(".")[0] == top)
            if not members:
                continue
            lines.append(f'subgraph "cluster_{top}" {{ label="{title}"; style="rounded,dashed"; color="#888888";')
            lines.extend(f'"{node}" [label="{node.split(".")[-1]}", fillcolor="{color}"];' for node in members)
            lines.append("}")
        lines.extend(f'"{source}" -> "{target}" [color="#555555"];' for source, target in sorted(edges))
        lines.append("}")
        return "\n".join(lines)

    @staticmethod
    def _node(parts: tuple[str, ...] | list[str]) -> str:
        parts = [part for part in parts if part != "__init__"]
        if parts and parts[0] == "domain" and len(parts) > 1:
            return f"domain.{parts[1]}"
        return parts[0] if parts else "invoice_ingestion"

    @staticmethod
    def _imports(path: pathlib.Path) -> list[str]:
        names = []
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("invoice_ingestion."):
                names.append(node.module)
        return names


class InfrastructureDiagram:
    """Resources and dependencies of the deployed Pulumi stack, grouped by AWS service."""

    _SKIPPED = ("pulumi:pulumi:Stack", "pulumi:providers:")
    _COLORS = {
        "s3": "#7AA116",
        "sqs": "#E7157B",
        "lambda": "#ED7100",
        "dynamodb": "#C925D1",
        "iam": "#DD344C",
        "ecr": "#ED7100",
        "secretsmanager": "#DD344C",
        "scheduler": "#E7157B",
        "sns": "#E7157B",
        "cloudwatch": "#E7157B",
        "index": "#2496ED",
    }

    def __init__(self, stack: str) -> None:
        self._stack = stack

    def dot(self) -> str:
        exported = subprocess.run(
            ["pulumi", "stack", "export", "--stack", self._stack],
            cwd=ROOT / "pulumi",
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        resources = [
            resource
            for resource in json.loads(exported)["deployment"]["resources"]
            if not resource["type"].startswith(self._SKIPPED)
        ]
        known = {resource["urn"] for resource in resources}
        services: dict[str, list[dict[str, str]]] = {}
        for resource in resources:
            services.setdefault(self._service(resource["type"]), []).append(resource)
        lines = [
            "digraph infra {",
            "rankdir=LR; fontname=Helvetica; nodesep=0.25; ranksep=0.9;",
            'node [shape=box, style="rounded,filled", fontname=Helvetica, fontsize=10, fontcolor=white];',
        ]
        for service, members in sorted(services.items()):
            color = self._COLORS.get(service, "#555555")
            title = "Docker image" if service == "index" else service.upper()
            lines.append(f'subgraph "cluster_{service}" {{ label="{title}"; style=rounded; color="{color}";')
            for resource in members:
                kind = resource["type"].rsplit(":", 1)[-1]
                name = resource["urn"].rsplit("::", 1)[-1]
                lines.append(f'"{resource["urn"]}" [label="{name}\\n({kind})", fillcolor="{color}"];')
            lines.append("}")
        for resource in resources:
            for dependency in sorted(set(resource.get("dependencies", []))):
                if dependency in known:
                    lines.append(f'"{dependency}" -> "{resource["urn"]}" [color="#777777"];')
        lines.append("}")
        return "\n".join(lines)

    @staticmethod
    def _service(resource_type: str) -> str:
        return resource_type.split(":")[1].split("/")[0].removesuffix("_")


class DiagramRenderer:
    def __init__(self, output: pathlib.Path) -> None:
        self._output = output

    def render(self, name: str, dot: str) -> pathlib.Path:
        self._output.mkdir(parents=True, exist_ok=True)
        (self._output / f"{name}.dot").write_text(f"{dot}\n")
        target = self._output / f"{name}.png"
        subprocess.run(["dot", "-Tpng", "-Gdpi=170", "-o", str(target)], input=dot, text=True, check=True)
        return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack", default="dev")
    parser.add_argument("--output", type=pathlib.Path, default=ROOT / "docs" / "diagrams")
    arguments = parser.parse_args()
    renderer = DiagramRenderer(output=arguments.output)
    print(renderer.render("code_layers", CodeLayerDiagram().dot()))
    try:
        print(renderer.render("infrastructure", InfrastructureDiagram(stack=arguments.stack).dot()))
    except subprocess.CalledProcessError as error:
        print(f"Infrastructure diagram skipped (no Pulumi stack available): {error.stderr}", file=sys.stderr)
