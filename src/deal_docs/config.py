"""Loading the field-set configuration file."""

from __future__ import annotations

from pathlib import Path

import yaml

CONFIG_RELATIVE_PATH = Path("config") / "fields.yaml"
# <project root>/config/fields.yaml for a source checkout or `pip install -e .`
PROJECT_CONFIG = Path(__file__).resolve().parents[2] / CONFIG_RELATIVE_PATH


class ConfigError(ValueError):
    """Raised when the field configuration is missing or malformed."""


def find_default_config() -> Path:
    """Return ``config/fields.yaml`` from the current folder, else from the project root."""
    for candidate in (Path.cwd() / CONFIG_RELATIVE_PATH, PROJECT_CONFIG):
        if candidate.is_file():
            return candidate
    raise ConfigError(
        f"No {CONFIG_RELATIVE_PATH.as_posix()} found in the current folder or the project "
        "root; pass --config PATH/TO/fields.yaml"
    )


def load_field_set(config_path: Path | None = None, name: str | None = None) -> list[str]:
    """Return the list of column names for field set ``name``.

    If ``config_path`` is None, :func:`find_default_config` locates the file.
    If ``name`` is None, the set named by the config's ``default`` key is used.
    """
    if config_path is None:
        config_path = find_default_config()
    if not config_path.is_file():
        raise ConfigError(f"Field config not found: {config_path}")

    with config_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    sets = data.get("field_sets")
    if not isinstance(sets, dict) or not sets:
        raise ConfigError(f"{config_path} must define a non-empty 'field_sets' mapping")

    chosen = name or data.get("default")
    if chosen is None:
        raise ConfigError("No field set given and no 'default' in config")
    if chosen not in sets:
        raise ConfigError(f"Unknown field set '{chosen}'. Available: {', '.join(sorted(sets))}")

    fields = sets[chosen]
    if not isinstance(fields, list) or not all(isinstance(f, str) for f in fields) or not fields:
        raise ConfigError(f"Field set '{chosen}' must be a non-empty list of strings")
    return fields
