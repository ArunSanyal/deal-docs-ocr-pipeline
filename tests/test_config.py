from pathlib import Path

import pytest

from deal_docs import config
from deal_docs.config import ConfigError, load_field_set

CONFIG = Path(__file__).resolve().parents[1] / "config" / "fields.yaml"


def test_default_set_is_loaded():
    assert load_field_set(CONFIG)[0] == "Closing Dates"


def test_named_set():
    assert "Issuer Address" in load_field_set(CONFIG, "counsel_and_address")


def test_unknown_set_lists_available():
    with pytest.raises(ConfigError, match="qualified_ipo"):
        load_field_set(CONFIG, "does_not_exist")


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError):
        load_field_set(tmp_path / "nope.yaml")


def test_default_config_found_from_another_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert config.find_default_config() == CONFIG
    assert load_field_set()[0] == "Closing Dates"


def test_default_config_prefers_current_folder(tmp_path, monkeypatch):
    local = tmp_path / "config" / "fields.yaml"
    local.parent.mkdir()
    local.write_text("default: s\nfield_sets:\n  s: [Only]\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_field_set() == ["Only"]


def test_no_default_config_says_to_pass_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config, "PROJECT_CONFIG", tmp_path / "missing.yaml")
    with pytest.raises(ConfigError, match="pass --config"):
        load_field_set()
