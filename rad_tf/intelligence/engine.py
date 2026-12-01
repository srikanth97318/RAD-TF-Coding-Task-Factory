from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import networkx as nx

from rad_tf.config.loader import load_target_repository_config
from rad_tf.integrity.repository import get_git_status, verify_integrity
from rad_tf.intelligence.analyzer import analyze_source_file, module_name, source_snippet


def python_files(repo: Path) -> list[Path]:
    roots = [repo / "src", repo / "tests"]
    files = [
        path
        for root in roots
        if root.exists()
        for path in sorted(root.rglob("*.py"))
        if "__pycache__" not in path.parts
    ]
    return sorted(files, key=lambda path: path.relative_to(repo).as_posix())


def resolve_relative_import(repo: Path, source_mod: str, imported: str) -> str | None:
    if not imported.startswith("."):
        return imported.split(".")[0] if imported else None
    dots = len(imported) - len(imported.lstrip("."))
    remainder = imported[dots:]
    source_parts = source_mod.split(".")
    base = source_parts[: len(source_parts) - dots] if dots else source_parts
    if remainder:
        base.extend(remainder.split("."))
    return ".".join(base)


def analyze_repository(repo: str | Path, config_path: str | Path) -> dict[str, Any]:
    repo = Path(repo)
    config = load_target_repository_config(config_path)
    integrity = verify_integrity(repo, config_path)
    if not integrity["commit_matches"]:
        raise RuntimeError("Target commit does not match the pinned Phase 1 base commit")
    if integrity["dirty"]:
        raise RuntimeError(
            "Target working tree is dirty; analysis was stopped without modifying source"
        )

    graph = nx.MultiDiGraph()
    graph.graph["base_commit"] = config["base_commit"]
    graph.graph["relationship_types"] = [
        "module_import_static",
        "class_inheritance_static",
        "test_source_inferred",
        "symbol_call_static",
    ]

    analyses = [analyze_source_file(repo, path) for path in python_files(repo)]
    symbols: list[dict[str, Any]] = []
    modules: list[dict[str, Any]] = []
    test_inventory: list[dict[str, Any]] = []
    parse_errors: list[dict[str, Any]] = []

    for analysis in analyses:
        module = analysis["module"]
        graph.add_node(module, type="module", file=analysis["file"], static=True)
        modules.append({
            "name": module,
            "file": analysis["file"],
            "imports": analysis["imports"],
            "parse_error": analysis["parse_error"],
            "symbol_count": len(analysis["symbols"]),
        })
        if analysis["parse_error"]:
            parse_errors.append({"file": analysis["file"], **analysis["parse_error"]})
        for symbol in analysis["symbols"]:
            item = dict(symbol)
            item["snippet"] = source_snippet(repo / item["file"], item["line"])
            symbols.append(item)
            graph.add_node(
                f"{module}:{item['name']}",
                type=item["type"],
                public=item["public"],
                static=True,
            )
            graph.add_edge(
                module,
                f"{module}:{item['name']}",
                relationship="module_contains",
                discovery="static",
            )

            if item["type"] in {"test_function", "method"} and item["is_test"]:
                test_inventory.append({
                    "name": item["name"],
                    "signature": item["signature"],
                    "file": item["file"],
                    "line": item["line"],
                    "module": item["module"],
                    "class_name": item.get("class_name"),
                    "related_source_modules": [],
                    "related_source_symbols": [],
                })

    module_names = {module["name"] for module in modules}
    for analysis in analyses:
        source_mod = analysis["module"]
        for imported in analysis["imports"]:
            target = resolve_relative_import(repo, source_mod, imported)
            if target in module_names:
                graph.add_edge(
                    source_mod,
                    target,
                    relationship="imports",
                    discovery="static",
                )

    symbol_lookup = {f"{item['module']}:{item['name']}": item for item in symbols}
    for symbol in symbols:
        if symbol["type"] == "class":
            for base in symbol["bases"]:
                matches = [
                    key for key, item in symbol_lookup.items()
                    if item["name"] == base.split(".")[-1]
                ]
                for key in matches:
                    graph.add_edge(
                        f"{symbol['module']}:{symbol['name']}",
                        key,
                        relationship="inherits",
                        discovery="static",
                    )

        for call in next(
            (analysis["calls"] for analysis in analyses if analysis["file"] == symbol["file"]),
            [],
        ):
            if call["line"] < symbol["line"] or call["line"] > symbol["line"] + 80:
                continue
            called = call["name"].split(".")[-1].split("(")[0]
            matches = [
                key for key, item in symbol_lookup.items()
                if item["name"] == called and item["file"] != symbol["file"]
            ]
            for key in matches[:5]:
                graph.add_edge(
                    f"{symbol['module']}:{symbol['name']}",
                    key,
                    relationship="calls",
                    discovery="inferred_from_ast",
                )

    test_analyses = [analysis for analysis in analyses if "/tests/" in "/" + analysis["file"]]
    for test in test_inventory:
        imports = next(
            (analysis["imports"] for analysis in test_analyses if analysis["file"] == test["file"]),
            [],
        )
        related_modules: set[str] = set()
        for imported in imports:
            target = resolve_relative_import(repo, test["module"], imported)
            if target:
                related_modules.add(target)
        stem = Path(test["file"]).stem
        for module in module_names:
            if module.endswith(stem.removeprefix("test_")):
                related_modules.add(module)
        test["related_source_modules"] = sorted(related_modules)
        for module in test["related_source_modules"]:
            graph.add_edge(
                test["module"] + ":" + test["name"],
                module,
                relationship="tests",
                discovery="inferred",
            )

    nodes = []
    for node, attributes in sorted(graph.nodes(data=True)):
        nodes.append({"id": node, **attributes})
    edges = []
    for source, target, attributes in sorted(
        graph.edges(data=True, keys=False),
        key=lambda edge: (str(edge[0]), str(edge[1]), str(edge[2].get("relationship", ""))),
    ):
        edges.append({"source": source, "target": target, **attributes})

    dependency_graph = {
        "base_commit": config["base_commit"],
        "directed": True,
        "relationship_types": list(graph.graph["relationship_types"]),
        "nodes": nodes,
        "edges": edges,
    }
    symbol_index = {
        "base_commit": config["base_commit"],
        "count": len(symbols),
        "symbols": sorted(symbols, key=lambda item: (item["file"], item["line"], item["name"])),
        "test_to_source": {
            f"{test['file']}:{test['line']}:{test['name']}": test["related_source_modules"]
            for test in test_inventory
        },
    }
    test_report = {
        "base_commit": config["base_commit"],
        "test_count": len(test_inventory),
        "tests": sorted(test_inventory, key=lambda item: (item["file"], item["line"], item["name"])),
        "parse_errors": parse_errors,
    }
    repository_map = build_repository_map(repo, config, modules, symbols, test_report)
    markdown = build_repository_markdown(repository_map, symbols, parse_errors)
    return {
        "integrity": integrity,
        "modules": modules,
        "symbols": symbol_index,
        "dependency_graph": dependency_graph,
        "test_inventory": test_report,
        "repository_map": repository_map,
        "repository_markdown": markdown,
        "parse_errors": parse_errors,
    }


def build_repository_map(repo: Path, config: dict[str, Any], modules: list[dict[str, Any]], symbols: list[dict[str, Any]], tests: dict[str, Any]) -> dict[str, Any]:
    categories: dict[str, list[str]] = defaultdict(list)
    keywords = {
        "Commands and groups": ("core", "decorators"),
        "Context": ("core", "globals"),
        "Parameters and types": ("types",),
        "Shell completion": ("shell_completion", "parser"),
        "Exceptions": ("exceptions",),
        "Prompts": ("termui", "_termui_impl"),
        "File handling": ("utils", "_compat"),
        "Testing utilities": ("testing",),
        "Formatting": ("formatting",),
        "Compatibility": ("_compat", "_winconsole"),
    }
    for module in modules:
        name = module["name"].split(".")[-1]
        for category, needles in keywords.items():
            if name in needles:
                categories[category].append(module["file"])
    return {
        "repository_name": config["repository_name"],
        "repository_url": config["repository_url"],
        "base_commit": config["base_commit"],
        "selected_tag": config["selected_tag"],
        "module_count": len(modules),
        "symbol_count": len(symbols),
        "test_count": tests["test_count"],
        "components": {key: sorted(set(paths)) for key, paths in sorted(categories.items())},
        "public_symbols": sum(1 for item in symbols if item["public"]),
        "modules": modules,
    }


def build_repository_markdown(repository_map: dict[str, Any], symbols: list[dict[str, Any]], parse_errors: list[dict[str, Any]]) -> str:
    lines = [
        "# Click Repository Analysis",
        "",
        f"- Repository: `{repository_map['repository_name']}`",
        f"- Tag: `{repository_map['selected_tag']}`",
        f"- Base commit: `{repository_map['base_commit']}`",
        f"- Modules: {repository_map['module_count']}",
        f"- Symbols: {repository_map['symbol_count']}",
        f"- Public symbols: {repository_map['public_symbols']}",
        f"- Tests: {repository_map['test_count']}",
        "",
        "## Discovered components",
        "",
    ]
    for name, paths in repository_map["components"].items():
        lines.append(f"- **{name}:** " + (", ".join(f"`{path}`" for path in paths) if paths else "not found"))
    lines.extend(["", "## Analysis notes", "", "- Relationships marked `static` are discovered directly by AST/import analysis.", "- Test-to-source relationships marked `inferred` use imports or test filename/module matching.", "- The symbol index includes source and pytest test symbols.", "- No source files are modified by analysis.", ""])
    if parse_errors:
        lines.extend(["## Parsing errors", ""])
        for error in parse_errors:
            lines.append(f"- `{error['file']}` line {error['line']}: {error['message']}")
    else:
        lines.extend(["## Parsing errors", "", "None."])
    return "\n".join(lines) + "\n"


def write_analysis_reports(report: dict[str, Any], output_dir: str | Path) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    payloads = {
        "repository_map.json": report["repository_map"],
        "symbol_index.json": report["symbols"],
        "dependency_graph.json": report["dependency_graph"],
        "test_inventory.json": report["test_inventory"],
        "repository_analysis.md": report["repository_markdown"],
    }
    written: dict[str, Path] = {}
    for name, payload in payloads.items():
        path = output / name
        if name.endswith(".json"):
            path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        else:
            path.write_text(str(payload), encoding="utf-8")
        written[name] = path
    return written
