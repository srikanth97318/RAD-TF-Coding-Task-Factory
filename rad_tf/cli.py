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
from rad_tf.validation.engine import (
    agent_failure_report,
    harbor_validation_report,
    reproducibility_report,
    run_mutation_lab,
)
from rad_tf.task_generation.generator import generate_task_packages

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


def command_validate_tasks(_: argparse.Namespace) -> int:
    try:
        report = harbor_validation_report(PROJECT_ROOT)
        reports = PROJECT_ROOT / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        (reports / "harbor_validation_report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json(report)
    return 0 if report["status"] == "passed" else 1


def command_run_mutation_lab(_: argparse.Namespace) -> int:
    try:
        report = run_mutation_lab(PROJECT_ROOT)
        path = PROJECT_ROOT / "reports" / "mutation_report.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json(report)
    return 0


def command_generate_final_report(_: argparse.Namespace) -> int:
    try:
        harbor = harbor_validation_report(PROJECT_ROOT)
        mutation_path = PROJECT_ROOT / "reports" / "mutation_report.json"
        mutation = json.loads(mutation_path.read_text(encoding="utf-8")) if mutation_path.is_file() else run_mutation_lab(PROJECT_ROOT)
        agent = agent_failure_report(PROJECT_ROOT)
        provenance = reproducibility_report(PROJECT_ROOT)
        reports = PROJECT_ROOT / "reports"
        payloads = {
            "harbor_validation_report.json": harbor,
            "mutation_report.json": mutation,
            "agent_failure_report.json": agent,
            "reproducibility_report.json": provenance,
        }
        for name, payload in payloads.items():
            (reports / name).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        lines = [
            "# RAD-TF 2.0 Final Summary",
            "",
            f"- Base commit: `{harbor['base_commit']}`",
            f"- Harbor validation: **{harbor['status']}**",
            f"- Harbor 0.25.x: `{harbor['harbor_version']}`",
            f"- Mutation detection rate: {mutation['mutation_detection_rate']:.3f}",
            f"- Agent execution: **unavailable** (no non-oracle agent runs)",
            "",
            "## Harbor task results",
            "",
        ]
        for task in harbor["tasks"]:
            lines.append(
                f"- `{task['task']}`: nop={task['nop']['reward']}, oracle={task['oracle']['reward']}, expected={task['expected']}"
            )
        lines.extend(["", "## Mutation summary", "", f"- Generated: {mutation['total_mutants_generated']}", f"- Valid: {mutation['valid_mutants']}", f"- Equivalent: {mutation['equivalent_mutants']}", f"- Detected: {mutation['mutants_detected']}", f"- Surviving: {mutation['surviving_mutants']}", "", "## Limitation", "", "No-op and oracle rewards are from actual Harbor Docker executions. Agent performance is unavailable because no non-oracle AI agent was run.", ""])
        (reports / "final_summary.md").write_text("\n".join(lines), encoding="utf-8")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json({
        "harbor_status": harbor["status"],
        "mutation_detection_rate": mutation["mutation_detection_rate"],
        "agent_status": agent["status"],
        "reports": ["harbor_validation_report.json", "mutation_report.json", "agent_failure_report.json", "reproducibility_report.json", "final_summary.md"],
    })
    return 0 if harbor["status"] == "passed" else 1


def command_generate_task_packages(args: argparse.Namespace) -> int:
    try:
        report = generate_task_packages(
            project_root=PROJECT_ROOT,
            output_dir=args.output_dir,
            candidate=args.candidate,
            count=args.count,
            seed=args.seed,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print_json(report)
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
    subparsers.add_parser("validate-tasks", help="Parse actual Harbor validation outputs")
    subparsers.add_parser("run-mutation-lab", help="Run deterministic source mutants")
    subparsers.add_parser("generate-final-report", help="Generate final evidence reports")
    generate_packages = subparsers.add_parser(
        "generate-task-packages",
        help="Generate complete Harbor task packages from selected candidates",
    )
    generate_packages.add_argument("--candidate", help="Candidate task ID or unique text match")
    generate_packages.add_argument("--count", type=int, default=1, help="Number of candidates to generate")
    generate_packages.add_argument("--output-dir", default=str(PROJECT_ROOT / "generated_tasks"), help="Package output directory")
    generate_packages.add_argument("--seed", type=int, default=0, help="Deterministic candidate selection seed")
    generate_packages.add_argument("--dry-run", action="store_true", help="Plan packages without writing files")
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
        "validate-tasks": command_validate_tasks,
        "run-mutation-lab": command_run_mutation_lab,
        "generate-final-report": command_generate_final_report,
        "generate-task-packages": command_generate_task_packages,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
