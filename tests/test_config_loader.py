import json

import pytest

from rad_tf.config.loader import ConfigurationError, load_json, load_target_repository_config


def test_load_json(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"name": "click"}), encoding="utf-8")
    assert load_json(path) == {"name": "click"}


def test_load_json_missing_file(tmp_path):
    with pytest.raises(ConfigurationError, match="does not exist"):
        load_json(tmp_path / "missing.json")


def test_load_json_invalid(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Invalid JSON"):
        load_json(path)


def test_load_target_config_requires_fields(tmp_path):
    path = tmp_path / "target.json"
    path.write_text(json.dumps({"repository_name": "click"}), encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Missing required"):
        load_target_repository_config(path)
