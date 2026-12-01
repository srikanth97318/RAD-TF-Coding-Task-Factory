from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigurationError(ValueError):
    """Raised when RAD-TF configuration cannot be loaded or validated."""


def load_json(path: str | Path) -> dict[str, Any]:
    """Load one JSON object from disk."""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigurationError(f"Configuration file does not exist: {config_path}")
    try:
        value = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"Invalid JSON in {config_path}: {exc.msg} at line {exc.lineno}"
        ) from exc
    except OSError as exc:
        raise ConfigurationError(f"Cannot read {config_path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConfigurationError(f"Configuration must contain a JSON object: {config_path}")
    return value


def load_target_repository_config(path: str | Path) -> dict[str, Any]:
    """Load and validate required target-repository fields."""
    value = load_json(path)
    required = (
        "repository_name",
        "repository_url",
        "selected_tag",
        "base_commit",
        "primary_language",
        "test_framework",
    )
    missing = [key for key in required if key not in value]
    if missing:
        raise ConfigurationError(
            f"Missing required configuration fields: {', '.join(missing)}"
        )
    return value
