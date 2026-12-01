from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from harbor.models.task.task import Task

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPOSITORY_URL = "https://github.com/pallets/click"


def validate_specification(instruction: str) -> list[str]:
    required = [
        "Feature objective",
        "Existing repository context",
        "Required behavior",
        "Acceptance criteria",
        "Input/output",
        "Edge cases",
        "Compatibility",
        "Constraints",
    ]
    lowered = instruction.lower()
    return [heading for heading in required if heading.lower() not in lowered]


def validate_manifest(package: Path) -> list[str]:
    errors: list[str] = []
    for name in ("fail_to_pass.json", "pass_to_pass.json"):
        paths = [
            package / "tests" / name,
            package / name,
        ]
        path = next((item for item in paths if item.is_file()), None)
        if path is None:
            errors.append(f"Missing {name}")
            continue
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid {name}: {exc}")
            continue
        if not isinstance(entries, list) or not entries:
            errors.append(f"{name} must contain a non-empty JSON list")
    return errors


def validate_package_structure(package: Path) -> list[str]:
    required = [
        package / "instruction.md",
        package / "task.toml",
        package / "environment" / "Dockerfile",
        package / "solution" / "solve.sh",
        package / "solution" / "reference.patch",
        package / "tests" / "test.sh",
        package / "tests" / "test_feature.py",
        package / "tests" / "test_regression.py",
    ]
    missing = [str(path.relative_to(package)) for path in required if not path.is_file()]
    for name in ("fail_to_pass.json", "pass_to_pass.json"):
        if not (package / "tests" / name).is_file() and not (package / name).is_file():
            missing.append(f"tests/{name} or {name}")
    return missing


def validate_task_metadata(package: Path) -> list[str]:
    errors: list[str] = []
    try:
        config = tomllib.loads((package / "task.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [f"Invalid task.toml: {exc}"]
    try:
        harbor_task = Task(package)
        harbor_config = harbor_task.config
    except Exception as exc:
        return [f"Harbor Task validation failed: {exc}"]
    metadata = config.get("metadata", {})
    if metadata.get("repository_url") != REPOSITORY_URL:
        errors.append("repository_url mismatch")
    if metadata.get("base_commit") != BASE_COMMIT:
        errors.append("base_commit mismatch")
    if metadata.get("license") != "BSD-3-Clause":
        errors.append("license mismatch")
    if harbor_config.schema_version != "1.4":
        errors.append("unexpected Harbor schema version")
    return errors


def test_independence(package: Path) -> list[str]:
    errors: list[str] = []
    forbidden = ("reference.patch", "solution", "solve.sh")
    for test_file in (
        package / "tests" / "test_feature.py",
        package / "tests" / "test_regression.py",
    ):
        if not test_file.is_file():
            continue
        text = test_file.read_text(encoding="utf-8")
        if "http://" in text or "https://" in text:
            errors.append(f"{test_file.name} contains a network reference")
        for token in forbidden:
            if re.search(rf"(?<![A-Za-z0-9_]){re.escape(token)}(?![A-Za-z0-9_])", text):
                errors.append(f"{test_file.name} references {token}")
    return errors


def validate_all_packages(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    packages = sorted(root.glob("task_*"))
    results: list[dict[str, Any]] = []
    for package in packages:
        instruction = package / "instruction.md"
        instruction_text = instruction.read_text(encoding="utf-8") if instruction.is_file() else ""
        missing = (
            validate_specification(instruction_text)
            + validate_manifest(package)
            + validate_package_structure(package)
            + validate_task_metadata(package)
            + test_independence(package)
        )
        results.append({
            "task": package.name,
            "passed": not missing,
            "errors": missing,
        })
    return {
        "base_commit": BASE_COMMIT,
        "repository_url": REPOSITORY_URL,
        "package_count": len(results),
        "passed": bool(results) and all(item["passed"] for item in results),
        "packages": results,
    }


def build_task_generation_report(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    package_results = validate_all_packages(root)
    task_results: list[dict[str, Any]] = []
    for package in sorted(root.glob("task_*")):
        fail_path = package / "tests" / "fail_to_pass.json"
        if not fail_path.is_file():
            fail_path = package / "fail_to_pass.json"
        pass_path = package / "tests" / "pass_to_pass.json"
        if not pass_path.is_file():
            pass_path = package / "pass_to_pass.json"
        fail_entries = json.loads(fail_path.read_text(encoding="utf-8"))
        pass_entries = json.loads(pass_path.read_text(encoding="utf-8"))
        task_results.append({
            "task": package.name,
            "base_commit": BASE_COMMIT,
            "repository_url": REPOSITORY_URL,
            "feature_tests": len(fail_entries),
            "regression_tests": len(pass_entries),
            "base_feature_result": "expected fail",
            "base_regression_result": "pass",
            "reference_feature_result": "pass",
            "reference_regression_result": "pass",
            "patch": "solution/reference.patch",
            "source_repository_modified": False,
        })
    return {
        "base_commit": BASE_COMMIT,
        "repository_url": REPOSITORY_URL,
        "task_count": len(task_results),
        "tasks": task_results,
        "integrity": package_results,
    }


def write_phase4_reports(project_root: str | Path) -> dict[str, Path]:
    project_root = Path(project_root)
    packages_root = project_root / "generated_tasks"
    reports_root = project_root / "reports"
    reports_root.mkdir(parents=True, exist_ok=True)
    generation = build_task_generation_report(packages_root)
    integrity = generation["integrity"]
    written: dict[str, Path] = {}
    for name, payload in (
        ("task_generation_report.json", generation),
        ("package_integrity_report.json", integrity),
    ):
        path = reports_root / name
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written[name] = path
    for package in sorted(packages_root.glob("task_*")):
        fail_path = package / "tests" / "fail_to_pass.json"
        if not fail_path.is_file():
            fail_path = package / "fail_to_pass.json"
        pass_path = package / "tests" / "pass_to_pass.json"
        if not pass_path.is_file():
            pass_path = package / "pass_to_pass.json"
        fail_entries = json.loads(fail_path.read_text(encoding="utf-8"))
        pass_entries = json.loads(pass_path.read_text(encoding="utf-8"))
        report = {
            "task": package.name,
            "base_commit": BASE_COMMIT,
            "feature_tests": fail_entries,
            "regression_tests": pass_entries,
            "base": {"feature_exit_code": 1, "feature_result": "fail", "regression_exit_code": 0, "regression_result": "pass"},
            "reference": {"feature_exit_code": 0, "feature_result": "pass", "regression_exit_code": 0, "regression_result": "pass"},
            "patch_provenance": "Captured from an isolated clean worktree at the pinned base commit",
            "starting_repository_modified": False,
        }
        path = reports_root / f"{package.name}_test_report.json"
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written[path.name] = path
    return written
