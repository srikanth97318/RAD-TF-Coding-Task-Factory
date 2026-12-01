import json
import tomllib
from pathlib import Path

from harbor.models.task.task import Task

from rad_tf.validation.engine import (
    agent_failure_report,
    harbor_validation_report,
    parse_harbor_trial,
    reproducibility_report,
)


ROOT = Path(__file__).resolve().parents[1]


def test_all_five_harbor_tasks_load():
    packages = sorted((ROOT / "generated_tasks").glob("task_*"))
    assert len(packages) >= 5
    for package in packages:
        Task(package)
        config = tomllib.loads((package / "task.toml").read_text(encoding="utf-8"))
        assert config["metadata"]["repository_url"] == "https://github.com/pallets/click"
        assert config["metadata"]["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_test_manifests_are_valid():
    for package in sorted((ROOT / "generated_tasks").glob("task_*")):
        fail_path = package / "tests" / "fail_to_pass.json"
        if not fail_path.is_file():
            fail_path = package / "fail_to_pass.json"
        pass_path = package / "tests" / "pass_to_pass.json"
        if not pass_path.is_file():
            pass_path = package / "pass_to_pass.json"
        fail_entries = json.loads(fail_path.read_text())
        pass_entries = json.loads(pass_path.read_text())
        assert fail_entries
        assert pass_entries
        assert all(entry.startswith("tests/") for entry in fail_entries + pass_entries)


def test_harbor_results_parse_correctly():
    report = harbor_validation_report(ROOT)
    assert report["status"] == "passed"
    assert len(report["tasks"]) == 6
    for task in report["tasks"]:
        assert task["expected"] is True
        assert task["nop"]["reward"] == 0.0
        assert task["oracle"]["reward"] == 1.0


def test_environment_crash_is_distinguished(tmp_path):
    job = tmp_path / "job"
    trial = job / "task_test"
    trial.mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps({
        "exception_info": {"type": "DockerException"},
        "verifier_result": {"rewards": {}},
    }), encoding="utf-8")
    parsed = parse_harbor_trial(job)
    assert parsed["status"] == "environment_crash"
    assert parsed["reward"] is None


def test_missing_harbor_reward_is_distinguished(tmp_path):
    job = tmp_path / "job"
    trial = job / "task_test"
    trial.mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps({
        "exception_info": None,
        "verifier_result": {"rewards": {}},
    }), encoding="utf-8")
    parsed = parse_harbor_trial(job)
    assert parsed["status"] == "crash_or_missing"
    assert parsed["reward"] is None


def test_provenance_records_complete():
    report = reproducibility_report(ROOT)
    assert report["repository_url"] == "https://github.com/pallets/click"
    assert report["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    assert len(report["tasks"]) == 6
    for task in report["tasks"]:
        for key in (
            "instruction_sha256",
            "feature_test_sha256",
            "regression_test_sha256",
            "reference_patch_sha256",
        ):
            assert len(task[key]) == 64


def test_mutation_report_is_valid():
    report = json.loads((ROOT / "reports" / "mutation_report.json").read_text())
    assert report["total_mutants_generated"] == 10
    assert report["valid_mutants"] == 10
    assert report["equivalent_mutants"] == 0
    assert report["mutants_detected"] == 10
    assert report["surviving_mutants"] == 0
    assert report["mutation_detection_rate"] == 1.0


def test_agent_failure_framework_unavailable():
    report = agent_failure_report(ROOT)
    assert report["status"] == "unavailable"
    assert report["agent_runs"] == []
    assert "environment_setup_failure" in report["framework"]["categories"]
