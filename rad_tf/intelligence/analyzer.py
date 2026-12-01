from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Iterable

import networkx as nx


def signature_text(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    parts: list[str] = []
    all_args = list(node.args.posonlyargs) + list(node.args.args)
    defaults = [None] * (len(all_args) - len(node.args.defaults)) + list(node.args.defaults)
    for index, arg in enumerate(all_args):
        value = ast.unparse(arg.annotation) if arg.annotation else ""
        item = arg.arg + (": " + value if value else "")
        default = defaults[index]
        if default is not None:
            item += " = " + ast.unparse(default)
        parts.append(item)
    if node.args.vararg:
        value = ast.unparse(node.args.vararg.annotation) if node.args.vararg.annotation else ""
        parts.append("*" + node.args.vararg.arg + (": " + value if value else ""))
    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        value = ast.unparse(arg.annotation) if arg.annotation else ""
        item = arg.arg + (": " + value if value else "")
        if default is not None:
            item += " = " + ast.unparse(default)
        parts.append(item)
    if node.args.kwarg:
        value = ast.unparse(node.args.kwarg.annotation) if node.args.kwarg.annotation else ""
        parts.append("**" + node.args.kwarg.arg + (": " + value if value else ""))
    ret = ast.unparse(node.returns) if node.returns else ""
    return "(" + ", ".join(parts) + ")" + (" -> " + ret if ret else "")


def decorator_names(node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    names: list[str] = []
    for decorator in node.decorator_list:
        try:
            names.append(ast.unparse(decorator))
        except (AttributeError, ValueError):
            names.append(type(decorator).__name__)
    return names


def module_name(repo: Path, source: Path) -> str:
    try:
        rel = source.relative_to(repo)
    except ValueError:
        rel = source
    parts = list(rel.with_suffix("").parts)
    if parts and parts[0] == "src":
        parts = parts[1:]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) or "__root__"


def source_snippet(source: Path, line: int, context: int = 3) -> str:
    try:
        lines = source.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return ""
    start = max(1, line - context)
    end = min(len(lines), line + context)
    return "\n".join(f"{n}: {lines[n - 1]}" for n in range(start, end + 1))


def imported_module(alias: ast.Import | ast.ImportFrom) -> list[str]:
    if isinstance(alias, ast.Import):
        return [item.name for item in alias.names]
    if alias.module:
        prefix = "." * alias.level
        return [f"{prefix}{alias.module}"]
    return ["." * alias.level]


def analyze_source_file(repo: Path, source: Path) -> dict[str, Any]:
    rel = source.relative_to(repo).as_posix()
    mod = module_name(repo, source)
    try:
        text = source.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(source))
    except SyntaxError as exc:
        return {
            "symbols": [],
            "imports": [],
            "parse_error": {
                "line": exc.lineno,
                "message": exc.msg,
                "offset": exc.offset,
            },
            "file": rel,
            "module": mod,
            "calls": [],
            "raises": [],
        }
    except (OSError, UnicodeDecodeError) as exc:
        return {
            "symbols": [],
            "imports": [],
            "parse_error": {"line": None, "message": str(exc), "offset": None},
            "file": rel,
            "module": mod,
            "calls": [],
            "raises": [],
        }

    symbols: list[dict[str, Any]] = []
    imports: list[str] = []
    calls: list[dict[str, Any]] = []
    raises: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.extend(imported_module(node))
        if isinstance(node, ast.Call):
            try:
                calls.append({"name": ast.unparse(node.func), "line": node.lineno})
            except (AttributeError, ValueError):
                calls.append({"name": type(node.func).__name__, "line": node.lineno})
        if isinstance(node, ast.Raise):
            if node.exc is not None:
                try:
                    exception_text = ast.unparse(node.exc)
                    raises.append(exception_text.split("(", 1)[0])
                except (AttributeError, ValueError):
                    raises.append(type(node.exc).__name__)

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases: list[str] = []
            for base in node.bases:
                try:
                    bases.append(ast.unparse(base))
                except (AttributeError, ValueError):
                    bases.append(type(base).__name__)
            methods: list[str] = []
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    methods.append(item.name)
            symbols.append({
                "name": node.name,
                "type": "class",
                "file": rel,
                "line": node.lineno,
                "module": mod,
                "signature": f"class {node.name}",
                "docstring": ast.get_docstring(node, clean=True),
                "decorators": decorator_names(node),
                "bases": bases,
                "methods": methods,
                "related_symbols": bases + methods,
                "public": not node.name.startswith("_"),
                "is_test": False,
            })
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append({
                        "name": item.name,
                        "type": "method",
                        "file": rel,
                        "line": item.lineno,
                        "module": mod,
                        "signature": f"{item.name}{signature_text(item)}",
                        "docstring": ast.get_docstring(item, clean=True),
                        "decorators": decorator_names(item),
                        "bases": [],
                        "methods": [],
                        "related_symbols": [node.name],
                        "public": not item.name.startswith("_"),
                        "is_test": item.name.startswith("test_"),
                        "class_name": node.name,
                    })
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_test = node.name.startswith("test_")
            symbols.append({
                "name": node.name,
                "type": "test_function" if is_test else "function",
                "file": rel,
                "line": node.lineno,
                "module": mod,
                "signature": f"{node.name}{signature_text(node)}",
                "docstring": ast.get_docstring(node, clean=True),
                "decorators": decorator_names(node),
                "bases": [],
                "methods": [],
                "related_symbols": [],
                "public": not node.name.startswith("_"),
                "is_test": is_test,
            })

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    symbols.append({
                        "name": target.id,
                        "type": "constant",
                        "file": rel,
                        "line": node.lineno,
                        "module": mod,
                        "signature": target.id,
                        "docstring": None,
                        "decorators": [],
                        "bases": [],
                        "methods": [],
                        "related_symbols": [],
                        "public": not target.id.startswith("_"),
                        "is_test": False,
                    })
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            symbols.append({
                "name": node.target.id,
                "type": "type_definition" if isinstance(node.annotation, ast.Subscript) else "variable",
                "file": rel,
                "line": node.lineno,
                "module": mod,
                "signature": ast.unparse(node.annotation),
                "docstring": None,
                "decorators": [],
                "bases": [],
                "methods": [],
                "related_symbols": [],
                "public": not node.target.id.startswith("_"),
                "is_test": False,
            })

    return {
        "symbols": symbols,
        "imports": sorted(set(imports)),
        "parse_error": None,
        "file": rel,
        "module": mod,
        "calls": calls,
        "raises": sorted(set(raises)),
    }
