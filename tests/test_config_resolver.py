"""Tests for configuration resolution."""

import json
import tempfile
from pathlib import Path

from src.config.resolver import (
    load_openclaw_config,
    resolve_plugins_config,
    resolve_skills_config,
)


def test_load_missing_config() -> None:
    """Loading a non-existent config returns defaults."""
    config = load_openclaw_config(Path("/nonexistent/path/openclaw.json"))
    assert config.plugins.enabled is True
    assert config.skills.allow_bundled == ["*"]


def test_load_valid_config() -> None:
    """Loading a valid config file populates all sections."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as fh:
        json.dump(
            {
                "plugins": {
                    "enabled": True,
                    "deny": ["bad-plugin"],
                    "entries": {
                        "my-plugin": {
                            "enabled": True,
                            "config": {"key": "value"},
                        }
                    },
                },
                "skills": {
                    "allowBundled": ["skill-a", "skill-b"],
                    "entries": {
                        "my-skill": {
                            "enabled": True,
                            "apiKey": "secret",
                            "env": {"FOO": "bar"},
                        }
                    },
                },
            },
            fh,
        )
        fh.flush()
        config = load_openclaw_config(Path(fh.name))

    assert config.plugins.enabled is True
    assert "bad-plugin" in config.plugins.deny
    assert "my-plugin" in config.plugins.entries
    assert config.plugins.entries["my-plugin"].config == {"key": "value"}

    assert config.skills.allow_bundled == ["skill-a", "skill-b"]
    assert "my-skill" in config.skills.entries
    assert config.skills.entries["my-skill"].api_key == "secret"
    assert config.skills.entries["my-skill"].env == {"FOO": "bar"}


def test_resolve_plugins_empty() -> None:
    """Resolving an empty plugins dict returns defaults."""
    cfg = resolve_plugins_config({})
    assert cfg.enabled is True
    assert cfg.allow == []
    assert cfg.deny == []
    assert cfg.entries == {}


def test_resolve_skills_with_load_config() -> None:
    """Skills load config is properly parsed."""
    cfg = resolve_skills_config(
        {
            "load": {
                "extraDirs": ["/custom/skills"],
                "watch": True,
                "watchDebounceMs": 1000,
            },
            "install": {
                "preferBrew": True,
                "nodeManager": "pnpm",
            },
        }
    )
    assert cfg.load.extra_dirs == ["/custom/skills"]
    assert cfg.load.watch is True
    assert cfg.load.watch_debounce_ms == 1000
    assert cfg.install.prefer_brew is True
    assert cfg.install.node_manager == "pnpm"
