from __future__ import annotations

import importlib.metadata
import json
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Sequence

from rad_tf.config.loader import ConfigurationError, load_target_repository_config

COMMIT_HASH_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")


def validate_commit_hash(commit_hash: str) -> bool:
    """Return whether a string is exactly 40 hexadecimal characters."""
    return isinstance(commit_hash, str) and COMMIT_HASH_PATTERN.fullmatch(commit_hash) is not None


def is_git_repository(repository: str | Path) -> bool:
    """Return whether a directory contains a Git work tree."""
    path = Path(repository)
    if not path.is_dir():
        return False
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--git-dir"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def get_git_status(repository: str | Path) -> dict[str, Any]:
    """Get current commit and porcelain status entries."""
    path = Path(repository)
    if not is_git_repository(path):
        raise ConfigurationError(f"Target is not a Git repository: {path}")
    commit_result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if commit_result.returncode != 0:
        raise ConfigurationError(
            f"Cannot resolve HEAD for {path}: {commit_result.stderr.strip()}"
        )
    status_result = subprocess.run(
        ["git", "-C", str(path), "status", "--porcelain=v1", "--untracked-files=all"],
        capture_output=True,
        text=True,
        check=False,
    )
    if status_result.returncode != 0:
        raise ConfigurationError(
            f"Cannot inspect Git status for {path}: {status_result.stderr.strip()}"
        )
    entries = [line for line in status_result.stdout.splitlines() if line]
    tracked = [line for line in entries if not line.startswith("?? ")]
    untracked = [line[3:] for line in entries if line.startswith("?? ")]
    return {
        "commit": commit_result.stdout.strip(),
        "entries": entries,
        "tracked_modifications": tracked,
        "untracked_files": untracked,
        "dirty": bool(entries),
    }


def dependency_versions(packages: Sequence[str] = ("click", "pytest", "pip", "harbor")) -> dict[str, str | None]:
    """Record installed versions for selected dependencies."""
    versions: dict[str, str | None] = {}
    for package in packages:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return versions


def docker_status() -> dict[str, Any]:
    """Check Docker CLI and daemon availability without starting Docker."""
    docker = shutil.which("docker")
    if docker is None:
        return {"available": False, "running": False, "version": None, "error": "Docker CLI not found"}
    version = subprocess.run(
        ["docker", "version", "--format", "{{.Client.Version}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    info = subprocess.run(
        ["docker", "info"],
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "available": True,
        "running": info.returncode == 0,
        "version": version.stdout.strip() or None,
        "error": None if info.returncode == 0 else info.stderr.strip() or info.stdout.strip(),
    }


def verify_integrity(repository: str | Path, config_path: str | Path) -> dict[str, Any]:
    """Produce a structured integrity verification report."""
    repo = Path(repository)
    try:
        config = load_target_repository_config(config_path)
        base_commit = str(config["base_commit"])
        config_error = None
    except ConfigurationError as exc:
        base_commit = ""
        config_error = str(exc)
    valid_hash = validate_commit_hash(base_commit)
    repository_exists = repo.is_dir()
    git_repository = is_git_repository(repo)
    status: dict[str, Any] = {
        "commit": None,
        "entries": [],
        "tracked_modifications": [],
        "untracked_files": [],
        "dirty": False,
    }
    git_error = None
    if git_repository:
        try:
            status = get_git_status(repo)
        except ConfigurationError as exc:
            git_error = str(exc)

    current_commit = status["commit"]
    commit_matches = bool(valid_hash and current_commit and current_commit.lower() == base_commit.lower())
    return {
        "repository": str(repo),
        "repository_exists": repository_exists,
        "git_repository": git_repository,
        "configured_base_commit": base_commit,
        "base_commit_hash_valid": valid_hash,
        "current_commit": current_commit,
        "commit_matches": commit_matches,
        "tracked_modifications": status["tracked_modifications"],
        "untracked_files": status["untracked_files"],
        "dirty": status["dirty"],
        "status_entries": status["entries"],
        "python": {
            "version": platform.python_version(),
            "executable": platform.python_implementation(),
        },
        "dependencies": dependency_versions(),
        "docker": docker_status(),
        "git_error": git_error,
        "config_error": config_error,
        "passed": bool(repository_exists and git_repository and valid_hash and commit_matches and not status["dirty"] and git_error is None and config_error is None),
    }


def write_report(report: dict[str, Any], path: str | Path) -> Path:
    """Write a structured JSON report."""
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report_path
