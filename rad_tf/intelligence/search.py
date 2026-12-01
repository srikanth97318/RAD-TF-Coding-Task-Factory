from __future__ import annotations

from pathlib import Path
from typing import Iterable

from rad_tf.intelligence.analyzer import source_snippet


class SymbolIndex:
    def __init__(self, repository: str | Path, payload: dict) -> None:
        self.repository = Path(repository)
        self.payload = payload
        self.symbols = payload.get("symbols", [])

    def search_symbols(self, name: str) -> list[dict]:
        needle = name.lower()
        return [
            item for item in self.symbols
            if needle in item["name"].lower()
        ]

    def search_modules(self, name: str) -> list[str]:
        needle = name.lower()
        modules = sorted({item["module"] for item in self.symbols if needle in item["module"].lower()})
        return modules

    def search_classes(self, name: str = "") -> list[dict]:
        needle = name.lower()
        return [
            item for item in self.symbols
            if item["type"] == "class" and needle in item["name"].lower()
        ]

    def search_functions(self, name: str = "") -> list[dict]:
        needle = name.lower()
        return [
            item for item in self.symbols
            if item["type"] in {"function", "test_function", "method"}
            and needle in item["name"].lower()
        ]

    def tests_for_module(self, module: str) -> list[dict]:
        mappings = self.payload.get("test_to_source", {})
        matching_tests: set[str] = set()
        needle = module.lower()
        for test_id, source_modules in mappings.items():
            if any(needle in source_module.lower() for source_module in source_modules):
                matching_tests.add(test_id)
        if matching_tests:
            return [
                item for item in self.symbols
                if item["is_test"]
                and f"{item['file']}:{item['line']}:{item['name']}" in matching_tests
            ]
        return [
            item for item in self.symbols
            if item["is_test"]
            and (
                item["module"] == module
                or item["module"].startswith(module)
                or module in item["file"]
            )
        ]

    def callers_of(self, name: str) -> list[dict]:
        needle = name.lower()
        return [
            item for item in self.symbols
            if any(needle in related.lower() for related in item["related_symbols"])
        ]

    def dependencies_for(self, module: str, graph: dict) -> list[dict]:
        return [
            edge for edge in graph.get("edges", [])
            if edge["source"] == module
        ]

    def relevant_snippet(self, symbol: dict, context: int = 3) -> str:
        return source_snippet(self.repository / symbol["file"], symbol["line"], context)
