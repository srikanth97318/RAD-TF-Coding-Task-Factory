import json
import subprocess

from rad_tf.integrity.repository import (
    get_git_status,
    validate_commit_hash,
    verify_integrity,
)


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def create_repository(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "rad-tf@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "RAD-TF Test"], check=True)
    (repo / "tracked.txt").write_text("base", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "tracked.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "base"], check=True, capture_output=True)
    return repo


def write_config(path, commit):
    path.write_text(json.dumps({
        "repository_name": "test/repo",
        "repository_url": "https://example.invalid/test/repo",
        "selected_tag": "v1",
        "base_commit": commit,
        "primary_language": "Python",
        "test_framework": "pytest",
    }), encoding="utf-8")


def test_commit_hash_validation():
    assert validate_commit_hash("a" * 40)
    assert not validate_commit_hash("a" * 39)
    assert not validate_commit_hash("z" * 40)
    assert not validate_commit_hash(123)


def test_repository_existence_check(tmp_path):
    report = verify_integrity(tmp_path / "missing", tmp_path / "missing.json")
    assert report["repository_exists"] is False


def test_dirty_working_tree_detection(tmp_path):
    repo = create_repository(tmp_path)
    (repo / "tracked.txt").write_text("changed", encoding="utf-8")
    (repo / "untracked.txt").write_text("new", encoding="utf-8")
    status = get_git_status(repo)
    assert status["dirty"] is True
    assert status["tracked_modifications"]
    assert "untracked.txt" in status["untracked_files"]


def test_integrity_report_generation(tmp_path):
    repo = create_repository(tmp_path)
    commit = git(repo, "rev-parse", "HEAD")
    config = tmp_path / "target.json"
    write_config(config, commit)
    report = verify_integrity(repo, config)
    assert report["git_repository"] is True
    assert report["commit_matches"] is True
    assert report["dirty"] is False
    assert report["passed"] is True


def test_integrity_error_for_wrong_commit(tmp_path):
    repo = create_repository(tmp_path)
    config = tmp_path / "target.json"
    write_config(config, "b" * 40)
    report = verify_integrity(repo, config)
    assert report["commit_matches"] is False
    assert report["passed"] is False
