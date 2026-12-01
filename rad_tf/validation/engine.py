from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import importlib.metadata

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPOSITORY_URL = "https://github.com/pallets/click"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def latest_job_dir(root: Path) -> Path | None:
    if not root.is_dir():
        return None
    dirs = [path for path in root.iterdir() if path.is_dir()]
    return max(dirs, key=lambda path: path.name) if dirs else None


def parse_harbor_trial(job_dir: Path) -> dict[str, Any]:
    trial_dirs = [
        path for path in job_dir.iterdir()
        if path.is_dir() and path.name.startswith("task_")
    ]
    if not trial_dirs:
        return {"status": "crash_or_missing", "reward": None, "exception": "no trial directory"}
    trial = trial_dirs[0]
    result_path = trial / "result.json"
    if not result_path.is_file():
        return {"status": "crash_or_missing", "reward": None, "exception": "missing trial result.json"}
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"status": "crash_or_missing", "reward": None, "exception": str(exc)}
    exception = result.get("exception_info")
    rewards = result.get("verifier_result", {}).get("rewards", {})
    reward = rewards.get("reward")
    if exception is not None:
        status = "environment_crash"
    elif reward is None:
        status = "crash_or_missing"
    elif isinstance(reward, (int, float)):
        status = "validated"
    else:
        status = "crash_or_missing"
    return {
        "status": status,
        "reward": reward,
        "exception": exception,
        "trial_name": result.get("trial_name"),
        "task_name": result.get("task_name"),
        "started_at": result.get("started_at"),
        "finished_at": result.get("finished_at"),
    }


def harbor_validation_report(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root)
    tasks: list[dict[str, Any]] = []
    all_expected = True
    for number in range(1, 7):
        name = f"task_{number:03d}"
        nop_job = latest_job_dir(root / "results" / name / "nop")
        oracle_job = latest_job_dir(root / "results" / name / "oracle")
        nop = parse_harbor_trial(nop_job) if nop_job else {"status": "crash_or_missing", "reward": None}
        oracle = parse_harbor_trial(oracle_job) if oracle_job else {"status": "crash_or_missing", "reward": None}
        expected = nop.get("status") == "validated" and nop.get("reward") == 0.0
        expected = expected and oracle.get("status") == "validated" and oracle.get("reward") == 1.0
        all_expected = all_expected and expected
        tasks.append({
            "task": name,
            "nop": nop,
            "oracle": oracle,
            "nop_job": str(nop_job) if nop_job else None,
            "oracle_job": str(oracle_job) if oracle_job else None,
            "expected": expected,
        })
    return {
        "base_commit": BASE_COMMIT,
        "harbor_version": _version("harbor"),
        "status": "passed" if all_expected else "blocked",
        "tasks": tasks,
    }


MUTANTS: dict[str, list[tuple[str, str, str]]] = {
    "task_001": [
        ("remove-output-events", "src/click/testing.py", "        self.output_events = tuple(output_events)\n"),
        ("wrong-event-indices", "src/click/testing.py", "                    index=len(self.event_sink.events),"),
    ],
    "task_002": [
        ("remove-resolution-trace", "src/click/core.py", "        return self.get_parameter_resolution_trace()\n"),
        ("wrong-trace-source", "src/click/core.py", '                "source": source.name if source is not None else None,'),
    ],
    "task_003": [
        ("ascending-completion-order", "src/click/shell_completion.py", "    return sorted(items, key=lambda item: item.priority, reverse=True)\n"),
        ("accept-invalid-priority", "src/click/shell_completion.py", "        if isinstance(priority, bool) or not isinstance(priority, (int, float)):\n"),
    ],
    "task_004": [
        ("ignore-retry-limit", "src/click/termui.py", "    if max_retries is not None:\n"),
        ("negative-retry-accepted", "src/click/termui.py", "        if max_retries < 0:\n"),
    ],
    "task_005": [
        ("zero-progress-percentage", "src/click/_termui_impl.py", "        percentage = None if self.length is None else round(self.pct * 100.0, 6)\n"),
        ("incorrect-finished-state", "src/click/_termui_impl.py", '            "finished": self.finished,'),
    ],
}


def _mutate(text: str, task: str, mutant: str) -> str:
    if task == "task_001" and mutant == "remove-output-events":
        text = text.replace("    output_events: tuple[OutputEvent, ...]\n", "")
        text = text.replace("        self.output_events = tuple(output_events)\n", "")
    elif task == "task_001" and mutant == "wrong-event-indices":
        text = text.replace("index=len(self.event_sink.events)", "index=-1")
    elif task == "task_002" and mutant == "remove-resolution-trace":
        text = text.replace(
            "        return self.get_parameter_resolution_trace()\n",
            "        return {}\n",
            1,
        )
    elif task == "task_002" and mutant == "wrong-trace-source":
        text = text.replace(
            '"source": source.name if source is not None else None',
            '"source": "DEFAULT"',
        )
    elif task == "task_003" and mutant == "ascending-completion-order":
        text = text.replace("reverse=True", "reverse=False")
    elif task == "task_003" and mutant == "accept-invalid-priority":
        text = text.replace(
            "        if isinstance(priority, bool) or not isinstance(priority, (int, float)):\n"
            '            raise TypeError("priority must be a number")\n',
            "        priority = 0\n",
        )
    elif task == "task_004" and mutant == "ignore-retry-limit":
        text = text.replace(
            "    if max_retries is not None:\n",
            "    if False:\n",
            1,
        )
    elif task == "task_004" and mutant == "negative-retry-accepted":
        text = text.replace("        if max_retries < 0:\n", "        if False:\n")
    elif task == "task_005" and mutant == "zero-progress-percentage":
        text = text.replace(
            "percentage = None if self.length is None else round(self.pct * 100.0, 6)",
            "percentage = None if self.length is None else 0.0",
        )
    elif task == "task_005" and mutant == "incorrect-finished-state":
        text = text.replace('"finished": self.finished,', '"finished": False,')
    return text


def run_mutation_lab(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root)
    target = root / "target_repositories" / "click"
    task_results: list[dict[str, Any]] = []
    total_valid = total_equivalent = total_detected = total_surviving = 0
    with tempfile.TemporaryDirectory(prefix="rad_tf_mutation_") as temp:
        temp_root = Path(temp)
        for task_name, mutants in MUTANTS.items():
            for index, (mutant_name, source_rel, marker) in enumerate(mutants, start=1):
                work = temp_root / task_name / f"{index:02d}"
                work.mkdir(parents=True)
                subprocess.run(
                    ["git", "-C", str(target), "worktree", "add", "--detach", str(work), BASE_COMMIT],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                patch = root / "generated_tasks" / task_name / "solution" / "reference.patch"
                applied = subprocess.run(
                    ["git", "-C", str(work), "apply", str(patch)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                valid = applied.returncode == 0
                detected = False
                equivalent = False
                if valid:
                    source = work / source_rel
                    try:
                        text = source.read_text(encoding="utf-8")
                        text = _mutate(text, task_name, mutant_name)
                        source.write_text(text, encoding="utf-8")
                        compile(text, str(source), "exec")
                    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                        valid = False
                        source_error = str(exc)
                    else:
                        test_source = root / "generated_tasks" / task_name / "tests" / "test_feature.py"
                        target_test = work / "test_feature.py"
                        target_test.write_bytes(test_source.read_bytes())
                        run = subprocess.run(
                            ["python", "-m", "pytest", "-q", str(target_test)],
                            cwd=work,
                            env={**__import__("os").environ, "PYTHONPATH": str(work / "src")},
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        if run.returncode == 0:
                            detected = False
                            surviving = True
                            equivalent = False
                        else:
                            detected = True
                            surviving = False
                        task_results.append({
                            "task": task_name,
                            "mutant": mutant_name,
                            "valid": True,
                            "equivalent": equivalent,
                            "detected": detected,
                            "surviving": surviving,
                            "pytest_exit_code": run.returncode,
                        })
                        subprocess.run(
                            ["git", "-C", str(target), "worktree", "remove", "--force", str(work)],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        continue
                task_results.append({
                    "task": task_name,
                    "mutant": mutant_name,
                    "valid": False,
                    "equivalent": False,
                    "detected": False,
                    "surviving": False,
                    "pytest_exit_code": None,
                })
                subprocess.run(
                    ["git", "-C", str(target), "worktree", "remove", "--force", str(work)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
    for item in task_results:
        if item["valid"]:
            total_valid += 1
        if item["equivalent"]:
            total_equivalent += 1
        if item["detected"]:
            total_detected += 1
        if item["surviving"]:
            total_surviving += 1
    return {
        "base_commit": BASE_COMMIT,
        "limitations": "Mutation testing measures sensitivity to a small deterministic mutant set; it is not proof of correctness.",
        "total_mutants_generated": len(task_results),
        "valid_mutants": total_valid,
        "equivalent_mutants": total_equivalent,
        "mutants_detected": total_detected,
        "surviving_mutants": total_surviving,
        "mutation_detection_rate": (total_detected / total_valid if total_valid else 0.0),
        "tasks": task_results,
    }


def agent_failure_report(project_root: str | Path) -> dict[str, Any]:
    harbor = harbor_validation_report(project_root)
    return {
        "status": "unavailable",
        "agent_runs": [],
        "framework": {
            "categories": [
                "repository_misunderstanding",
                "requirement_omission",
                "implementation_logic",
                "regression",
                "edge_case_failure",
                "test_manipulation",
                "environment_setup_failure",
            ]
        },
        "harbor_nop_oracle_runs": harbor["tasks"],
        "note": "No non-oracle AI agent execution was run; agent performance data is unavailable.",
    }


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def reproducibility_report(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root)
    tasks: list[dict[str, Any]] = []
    for number in range(1, 7):
        task = f"task_{number:03d}"
        package = root / "generated_tasks" / task
        instruction = package / "instruction.md"
        patch = package / "solution" / "reference.patch"
        feature = package / "tests" / "test_feature.py"
        regression = package / "tests" / "test_regression.py"
        fail_manifest = package / "tests" / "fail_to_pass.json"
        if not fail_manifest.is_file():
            fail_manifest = package / "fail_to_pass.json"
        pass_manifest = package / "tests" / "pass_to_pass.json"
        if not pass_manifest.is_file():
            pass_manifest = package / "pass_to_pass.json"
        tasks.append({
            "task": task,
            "task_genome_id": f"CLICK-P3-{number:03d}",
            "instruction_sha256": sha256_file(instruction),
            "feature_test_sha256": sha256_file(feature),
            "regression_test_sha256": sha256_file(regression),
            "fail_to_pass_sha256": sha256_file(fail_manifest),
            "pass_to_pass_sha256": sha256_file(pass_manifest),
            "reference_patch_sha256": sha256_file(patch),
        })
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "repository_url": REPOSITORY_URL,
        "base_commit": BASE_COMMIT,
        "license": "BSD-3-Clause",
        "python_version": __import__("platform").python_version(),
        "dependency_versions": {
            package: _version(package)
            for package in ("click", "pytest", "networkx", "harbor", "pip")
        },
        "harbor_version": _version("harbor"),
        "docker_version": "Docker 29.9.2",
        "execution_commands": [
            "harbor run -p generated_tasks/task_NNN -a nop -k 1 -o results/task_NNN/nop --no-delete -y",
            "harbor run -p generated_tasks/task_NNN -a oracle -k 1 -o results/task_NNN/oracle --no-delete -y",
        ],
        "tasks": tasks,
    }
