"""Load and resolve OpenClaw configuration from disk.

Reads ``~/.openclaw/openclaw.json`` and normalises the ``plugins`` and
``skills`` sections into typed dataclasses.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from src.config.types import (
    OpenClawConfig,
    PluginEntryConfig,
    PluginInstallRecord,
    PluginsConfig,
    PluginSlotsConfig,
    SkillConfig,
    SkillsConfig,
    SkillsInstallConfig,
    SkillsLoadConfig,
)

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_DIR = Path.home() / ".openclaw"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "openclaw.json"


def load_openclaw_config(
    config_path: Optional[Path] = None,
) -> OpenClawConfig:
    """Load the OpenClaw configuration file and return typed config.

    Args:
        config_path: Override path to ``openclaw.json``. Defaults to
            ``~/.openclaw/openclaw.json``.

    Returns:
        Parsed configuration with plugin and skill sections.
    """
    path = config_path or DEFAULT_CONFIG_FILE
    if not path.exists():
        logger.warning("Config file not found at %s — using defaults", path)
        return OpenClawConfig()

    with open(path, "r", encoding="utf-8") as fh:
        raw: Dict[str, Any] = json.load(fh)

    plugins_cfg = resolve_plugins_config(raw.get("plugins", {}))
    skills_cfg = resolve_skills_config(raw.get("skills", {}))

    return OpenClawConfig(plugins=plugins_cfg, skills=skills_cfg, raw=raw)


def resolve_plugins_config(data: Dict[str, Any]) -> PluginsConfig:
    """Normalise a raw ``plugins`` dict into a ``PluginsConfig``."""
    entries: Dict[str, PluginEntryConfig] = {}
    for pid, entry_raw in (data.get("entries") or {}).items():
        entries[pid] = PluginEntryConfig(
            enabled=entry_raw.get("enabled"),
            config=entry_raw.get("config", {}),
        )

    installs: Dict[str, PluginInstallRecord] = {}
    for pid, inst_raw in (data.get("installs") or {}).items():
        installs[pid] = PluginInstallRecord(
            source=inst_raw.get("source", "npm"),
            spec=inst_raw.get("spec"),
            source_path=inst_raw.get("sourcePath"),
            install_path=inst_raw.get("installPath"),
            version=inst_raw.get("version"),
            installed_at=inst_raw.get("installedAt"),
        )

    slots_raw = data.get("slots") or {}
    slots = PluginSlotsConfig(memory=slots_raw.get("memory"))

    return PluginsConfig(
        enabled=data.get("enabled", True),
        allow=data.get("allow", []),
        deny=data.get("deny", []),
        slots=slots,
        entries=entries,
        installs=installs,
        load_paths=_extract_load_paths(data),
    )


def resolve_skills_config(data: Dict[str, Any]) -> SkillsConfig:
    """Normalise a raw ``skills`` dict into a ``SkillsConfig``."""
    entries: Dict[str, SkillConfig] = {}
    for name, entry_raw in (data.get("entries") or {}).items():
        entries[name] = SkillConfig(
            enabled=entry_raw.get("enabled"),
            api_key=entry_raw.get("apiKey"),
            env=entry_raw.get("env", {}),
            config=entry_raw.get("config", {}),
        )

    load_raw = data.get("load") or {}
    load = SkillsLoadConfig(
        extra_dirs=load_raw.get("extraDirs", []),
        watch=load_raw.get("watch", False),
        watch_debounce_ms=load_raw.get("watchDebounceMs", 500),
    )

    install_raw = data.get("install") or {}
    install = SkillsInstallConfig(
        prefer_brew=install_raw.get("preferBrew", False),
        node_manager=install_raw.get("nodeManager", "npm"),
    )

    return SkillsConfig(
        allow_bundled=data.get("allowBundled", ["*"]),
        load=load,
        install=install,
        entries=entries,
    )


def resolve_skill_entry_config(
    config: OpenClawConfig,
    skill_key: str,
) -> Optional[SkillConfig]:
    """Resolve per-skill configuration for a given skill key.

    Args:
        config: Full OpenClaw config.
        skill_key: The skill name / key to look up.

    Returns:
        The ``SkillConfig`` if one exists, otherwise ``None``.
    """
    return config.skills.entries.get(skill_key)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _extract_load_paths(data: Dict[str, Any]) -> list[str]:
    load_section = data.get("load") or {}
    return load_section.get("paths", [])
