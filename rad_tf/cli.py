from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
from pathlib import Path

from rad_tf.integrity.repository import (
    docker_status,
    verify_integrity,
)
from rad_tf.intelligence.engine import analyze_repository, write_analysis_reports
from rad_tf.intelligence.search import SymbolIndex
from rad_tf.discovery.engine import discover_features, write_discovery_reports

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TARGET_REPOSITORY = PROJECT_ROOT / "target_repositories" / "click"
TARGET_CONFIG = PROJECT_ROOT / "configs" / "target_repository.json"


def print_json(value: object) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def command_doctor(_: argparse.Namespace) -> int:
    report = {
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
        },
        "docker": docker_status(),
        "harbor": None,
        "project_root": str(PROJECT_ROOT),
        "target_config_exists": TARGET_CONFIG.is_file(),
    }
    harbor = shutil.which("harbor")
    if harbor:
        import importlib.metadata

        try:
            report["harbor"] = {
                "executable": harbor,
                "version": importlib.metadata.version("harbor"),
            }
        except importlib.metadata.PackageNotFoundError:
            report["harbor"] = {"executable": harbor, "version": None}
    print_json(report)
    return 0


def command_inspect_repository(_: argparse.Namespace) -> int:
    if not TARGET_CONFIG.is_file():
        print(json.dumps({"error": f"Missing configuration: {TARGET_CONFIG}"}, indent=2))
        return 2
    try:
        report = verify_integrity(TARGET_REPOSITORY, TARGET_CONFIG)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json(report)
    return 0


def command_verify_integrity(_: argparse.Namespace) -> int:
    try:
        report = verify_integrity(TARGET_REPOSITORY, TARGET_CONFIG)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json(report)
    return 0 if report["passed"] else 1


def command_analyze_repository(_: argparse.Namespace) -> int:
    try:
        report = analyze_repository(TARGET_REPOSITORY, TARGET_CONFIG)
        written = write_analysis_reports(report, PROJECT_ROOT / "reports")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json({
        "status": "analyzed",
        "base_commit": report["integrity"]["configured_base_commit"],
        "dirty": report["integrity"]["dirty"],
        "module_count": len(report["modules"]),
        "symbol_count": report["symbols"]["count"],
        "test_count": report["test_inventory"]["test_count"],
        "parse_error_count": len(report["parse_errors"]),
        "reports": {name: str(path) for name, path in written.items()},
    })
    return 0


def command_search_symbol(args: argparse.Namespace) -> int:
    index_path = PROJECT_ROOT / "reports" / "symbol_index.json"
    if not index_path.is_file():
        print(json.dumps({"error": "Symbol index not found; run analyze-repository first"}, indent=2))
        return 2
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    search = SymbolIndex(TARGET_REPOSITORY, payload)
    print_json({
        "query": args.name,
        "symbols": search.search_symbols(args.name),
    })
    return 0


def command_show_repository_map(_: argparse.Namespace) -> int:
    map_path = PROJECT_ROOT / "reports" / "repository_map.json"
    if not map_path.is_file():
        print(json.dumps({"error": "Repository map not found; run analyze-repository first"}, indent=2))
        return 2
    print_json(json.loads(map_path.read_text(encoding="utf-8")))
    return 0


def command_discover_features(_: argparse.Namespace) -> int:
    try:
        report = discover_features(TARGET_REPOSITORY, TARGET_CONFIG)
        written = write_discovery_reports(report, PROJECT_ROOT / "reports")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json({
        "status": "discovered",
        "base_commit": report["base_commit"],
        "candidate_count": len(report["feature_opportunities"]),
        "selected_count": report["selection"]["selected_count"],
        "sufficient": report["selection"]["sufficient"],
        "reports": {name: str(path) for name, path in written.items()},
    })
    return 0


def command_generate_task_genomes(_: argparse.Namespace) -> int:
    try:
        report = discover_features(TARGET_REPOSITORY, TARGET_CONFIG)
        written = write_discovery_reports(report, PROJECT_ROOT / "reports")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json({
        "base_commit": report["base_commit"],
        "genome_count": len(report["task_genomes"]),
        "selection": report["selection"],
        "reports": {
            name: str(path)
            for name, path in written.items()
            if name in {"task_genomes.json", "feature_discovery.md"}
        },
    })
    return 0


def command_rank_task_candidates(_: argparse.Namespace) -> int:
    try:
        report = discover_features(TARGET_REPOSITORY, TARGET_CONFIG)
        written = write_discovery_reports(report, PROJECT_ROOT / "reports")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json({
        "base_commit": report["base_commit"],
        "ranked_candidates": sorted(
            (
                {
                    "task_id": genome["task_id"],
                    "feature_domain": genome["feature_domain"],
                    "score": genome["candidate_score"]["total"],
                    "novelty_status": genome["novelty_evidence"]["status"],
                }
                for genome in report["task_genomes"]
            ),
            key=lambda item: (-item["score"], item["task_id"]),
        ),
        "selection": report["selection"],
        "reports": {
            name: str(path)
            for name, path in written.items()
            if name in {"task_similarity.json", "task_diversity.json", "novelty_evidence.json"}
        },
    })
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m rad_tf.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Report local runtime readiness")
    subparsers.add_parser("inspect-repository", help="Inspect target repository metadata")
    subparsers.add_parser("verify-integrity", help="Verify configured target integrity")
    subparsers.add_parser("analyze-repository", help="Analyze the pinned target repository")
    search = subparsers.add_parser("search-symbol", help="Search the repository symbol index")
    search.add_argument("name", help="Symbol name or partial name")
    subparsers.add_parser("show-repository-map", help="Show the generated repository map")
    subparsers.add_parser("discover-features", help="Discover repository-grounded feature opportunities")
    subparsers.add_parser("generate-task-genomes", help="Generate and validate Task Genomes")
    subparsers.add_parser("rank-task-candidates", help="Score and rank feature candidates")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    commands = {
        "doctor": command_doctor,
        "inspect-repository": command_inspect_repository,
        "verify-integrity": command_verify_integrity,
        "analyze-repository": command_analyze_repository,
        "search-symbol": command_search_symbol,
        "show-repository-map": command_show_repository_map,
        "discover-features": command_discover_features,
        "generate-task-genomes": command_generate_task_genomes,
        "rank-task-candidates": command_rank_task_candidates,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
