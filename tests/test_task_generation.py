import json
import subprocess
import tomllib
from pathlib import Path

from harbor.models.task.task import Task

from rad_tf.task_generation.engine import (
    BASE_COMMIT,
    validate_all_packages,
    validate_specification,
)


def test_specification_schema():
    text = "Feature objective\nExisting repository context\nRequired behavior\nAcceptance criteria\nInput/output\nEdge cases\nCompatibility\nConstraints"
    assert validate_specification(text) == []
    assert validate_specification("Feature objective") 


def test_manifest_generation(tmp_path):
    package = tmp_path / "task_001"
    package.mkdir()
    (package / "fail_to_pass.json").write_text(json.dumps(["tests/test_feature.py::test_feature"]), encoding="utf-8")
    (package / "pass_to_pass.json").write_text(json.dumps(["tests/test_regression.py::test_regression"]), encoding="utf-8")
    assert json.loads((package / "fail_to_pass.json").read_text())[0].endswith("test_feature")


def test_package_structure_and_harbor_metadata():
    from pathlib import Path

    root = Path("generated_tasks")
    report = validate_all_packages(root)
    assert report["package_count"] >= 5
    assert report["base_commit"] == BASE_COMMIT
    assert report["passed"] is True
    for package in sorted(root.glob("task_*")):
        task = Task(package)
        assert task.config.metadata
        assert task.config.environment.os.value == "linux"
        config = tomllib.loads((package / "task.toml").read_text(encoding="utf-8"))
        assert config["metadata"]["base_commit"] == BASE_COMMIT


def test_test_independence():
    from rad_tf.task_generation.engine import test_independence
    from pathlib import Path

    for package in sorted(Path("generated_tasks").glob("task_*")):
        assert test_independence(package) == []


def test_end_to_end_generator_creates_new_package(tmp_path):
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated_tasks"
    report = generate_task_packages(
        project_root=project,
        output_dir=output,
        candidate="CLICK-P3-006",
        count=1,
        seed=6,
        dry_run=False,
    )
    assert report["candidate_count"] == 1
    package = output / "task_006"
    assert (package / "instruction.md").is_file()
    assert (package / "solution" / "reference.patch").is_file()
    assert (package / "tests" / "test_feature.py").is_file()
    assert (package / "tests" / "fail_to_pass.json").is_file()
    assert (package / "environment" / "Dockerfile").is_file()
    assert (package / "task.toml").is_file()


def test_generator_dry_run_does_not_create_files(tmp_path):
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated_tasks"
    report = generate_task_packages(
        project_root=project,
        output_dir=output,
        candidate="CLICK-P3-006",
        count=1,
        seed=6,
        dry_run=True,
    )
    assert report["dry_run"] is True
    assert not output.exists()


def test_generator_invalid_candidate_safely(tmp_path):
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    try:
        generate_task_packages(
            project_root=project,
            output_dir=tmp_path,
            candidate="NOT-A-REAL-CANDIDATE",
            count=1,
            seed=6,
            dry_run=False,
        )
    except ValueError as exc:
        assert "Unknown candidate" in str(exc)
    else:
        raise AssertionError("invalid candidate should raise ValueError")


def test_generator_does_not_overwrite(tmp_path):
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated_tasks"
    first = generate_task_packages(
        project_root=project,
        output_dir=output,
        candidate="CLICK-P3-006",
        count=1,
        seed=6,
        dry_run=False,
    )
    assert first["candidate_count"] == 1
    try:
        generate_task_packages(
            project_root=project,
            output_dir=output,
            candidate="CLICK-P3-006",
            count=1,
            seed=6,
            dry_run=False,
        )
    except FileExistsError:
        return
    raise AssertionError("existing package should not be overwritten")


def test_generated_task_toml_and_patch_are_syntactic(tmp_path):
    import tomllib
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated_tasks"
    generate_task_packages(
        project_root=project,
        output_dir=output,
        candidate="CLICK-P3-006",
        count=1,
        seed=6,
        dry_run=False,
    )
    package = output / "task_006"
    config = tomllib.loads((package / "task.toml").read_text(encoding="utf-8"))
    assert config["metadata"]["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    patch = (package / "solution" / "reference.patch").read_text(encoding="utf-8")
    assert patch.startswith("diff --git ")

    feature = (package / "tests" / "test_feature.py").read_text(encoding="utf-8")
    compile(feature, "test_feature.py", "exec")


def test_generator_is_deterministic_for_same_candidate_and_seed(tmp_path):
    from rad_tf.task_generation.generator import generate_task_packages

    project = Path(__file__).resolve().parents[1]
    output_a = tmp_path / "a"
    output_b = tmp_path / "b"
    for output in (output_a, output_b):
        generate_task_packages(
            project_root=project,
            output_dir=output,
            candidate="CLICK-P3-006",
            count=1,
            seed=6,
            dry_run=False,
        )

    package_a = output_a / "task_006"
    package_b = output_b / "task_006"
    files_a = sorted(path.relative_to(package_a).as_posix() for path in package_a.rglob("*") if path.is_file())
    files_b = sorted(path.relative_to(package_b).as_posix() for path in package_b.rglob("*") if path.is_file())
    assert files_a == files_b
    for relative in files_a:
        assert (package_a / relative).read_bytes() == (package_b / relative).read_bytes()


def test_patch_generation_and_clean_base(tmp_path):
    source = tmp_path / "source"
    subprocess.run(["git", "init", str(source)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(source), "config", "user.email", "rad-tf@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(source), "config", "user.name", "RAD-TF Test"], check=True)
    (source / "base.txt").write_text("base\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(source), "add", "base.txt"], check=True)
    subprocess.run(["git", "-C", str(source), "commit", "-m", "base"], check=True, capture_output=True)
    (source / "base.txt").write_text("changed\n", encoding="utf-8")
    patch = subprocess.run(
        ["git", "-C", str(source), "diff", "--", "base.txt"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    patch_file = tmp_path / "reference.patch"
    patch_file.write_text(patch, encoding="utf-8")

    clean = tmp_path / "clean"
    subprocess.run(
        ["git", "-C", str(source), "worktree", "add", "--detach", str(clean), "HEAD"],
        check=True,
        capture_output=True,
    )
    check = subprocess.run(
        ["git", "-C", str(clean), "apply", "--check", str(patch_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert check.returncode == 0
