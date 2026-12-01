import json
import subprocess

from rad_tf.intelligence.analyzer import analyze_source_file
from rad_tf.intelligence.engine import analyze_repository
from rad_tf.intelligence.search import SymbolIndex


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def make_fixture_repository(tmp_path):
    repo = tmp_path / "fixture"
    (repo / "src" / "pkg").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "pkg" / "__init__.py").write_text(
        "from .models import Item\n",
        encoding="utf-8",
    )
    (repo / "src" / "pkg" / "models.py").write_text(
        '"""Models."""\n'
        "from dataclasses import dataclass\n\n"
        "@dataclass\n"
        "class Item:\n"
        "    name: str\n\n"
        "def build_item(name: str) -> Item:\n"
        "    return Item(name)\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_models.py").write_text(
        "from src.pkg.models import build_item\n\n"
        "def test_build_item():\n"
        "    assert build_item('x').name == 'x'\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "rad-tf@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "RAD-TF Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "fixture"], check=True, capture_output=True)
    commit = git(repo, "rev-parse", "HEAD")
    config = tmp_path / "target.json"
    config.write_text(json.dumps({
        "repository_name": "fixture/repo",
        "repository_url": "https://example.invalid/fixture/repo",
        "selected_tag": "v1",
        "base_commit": commit,
        "primary_language": "Python",
        "test_framework": "pytest",
    }), encoding="utf-8")
    return repo, config


def test_ast_extraction(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src" / "pkg").mkdir(parents=True)
    source = repo / "src" / "pkg" / "sample.py"
    source.write_text(
        "@decorator\n"
        "class Example(Base):\n"
        "    '''Example class.'''\n"
        "    def method(self, value: str = 'x') -> str:\n"
        "        return value\n\n"
        "def public(value: int) -> int:\n"
        "    raise ValueError(value)\n",
        encoding="utf-8",
    )
    analysis = analyze_source_file(repo, source)
    names = {item["name"]: item for item in analysis["symbols"]}
    assert names["Example"]["type"] == "class"
    assert names["Example"]["bases"] == ["Base"]
    assert names["method"]["type"] == "method"
    assert "value" in names["method"]["signature"]
    assert names["public"]["signature"].startswith("public")
    assert "ValueError" in analysis["raises"]


def test_symbol_index_and_search(tmp_path):
    repo, config = make_fixture_repository(tmp_path)
    report = analyze_repository(repo, config)
    index = report["symbols"]
    search = SymbolIndex(repo, index)
    assert search.search_symbols("build_item")
    assert search.search_classes("Item")
    assert search.search_functions("test_build")
    assert search.tests_for_module("pkg")


def test_dependency_graph_and_test_mapping(tmp_path):
    repo, config = make_fixture_repository(tmp_path)
    report = analyze_repository(repo, config)
    graph = report["dependency_graph"]
    assert graph["directed"] is True
    assert graph["nodes"]
    assert graph["edges"]
    test = report["test_inventory"]["tests"][0]
    assert test["related_source_modules"]


def test_invalid_source_file_handled(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    source = repo / "src" / "broken.py"
    source.write_text("def broken(:\n", encoding="utf-8")
    analysis = analyze_source_file(repo, source)
    assert analysis["symbols"] == []
    assert analysis["parse_error"]["message"]


def test_report_reproducibility(tmp_path):
    repo, config = make_fixture_repository(tmp_path)
    first = analyze_repository(repo, config)
    second = analyze_repository(repo, config)
    assert first["repository_map"] == second["repository_map"]
    assert first["symbols"] == second["symbols"]
    assert first["dependency_graph"] == second["dependency_graph"]
    assert first["test_inventory"] == second["test_inventory"]
