"""Configuration type definitions mirroring OpenClaw's config schema.

These dataclasses represent the plugin and skill configuration sections
found in ``~/.openclaw/openclaw.json``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Plugin configuration types
# ---------------------------------------------------------------------------


@dataclass
class PluginEntryConfig:
    """Per-plugin configuration stored under ``plugins.entries.<id>``."""

    enabled: Optional[bool] = None
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PluginSlotsConfig:
    """Mutual-exclusion slots. Currently only ``memory`` is supported."""

    memory: Optional[str] = None


@dataclass
class PluginInstallRecord:
    """Tracks how a plugin was installed so it can be updated later."""

    source: str = "npm"  # "npm" | "archive" | "path"
    spec: Optional[str] = None
    source_path: Optional[str] = None
    install_path: Optional[str] = None
    version: Optional[str] = None
    installed_at: Optional[str] = None


@dataclass
class PluginsConfig:
    """Top-level ``plugins`` section of the OpenClaw configuration."""

    enabled: bool = True
    allow: List[str] = field(default_factory=list)
    deny: List[str] = field(default_factory=list)
    slots: PluginSlotsConfig = field(default_factory=PluginSlotsConfig)
    entries: Dict[str, PluginEntryConfig] = field(default_factory=dict)
    installs: Dict[str, PluginInstallRecord] = field(default_factory=dict)
    load_paths: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Skill configuration types
# ---------------------------------------------------------------------------


@dataclass
class SkillConfig:
    """Per-skill configuration stored under ``skills.entries.<name>``."""

    enabled: Optional[bool] = None
    api_key: Optional[str] = None
    env: Dict[str, str] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SkillsLoadConfig:
    """Controls where skills are loaded from."""

    extra_dirs: List[str] = field(default_factory=list)
    watch: bool = False
    watch_debounce_ms: int = 500


@dataclass
class SkillsInstallConfig:
    """Controls how skill dependencies are installed."""

    prefer_brew: bool = False
    node_manager: str = "npm"


@dataclass
class SkillsConfig:
    """Top-level ``skills`` section of the OpenClaw configuration."""

    allow_bundled: List[str] = field(default_factory=lambda: ["*"])
    load: SkillsLoadConfig = field(default_factory=SkillsLoadConfig)
    install: SkillsInstallConfig = field(default_factory=SkillsInstallConfig)
    entries: Dict[str, SkillConfig] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Aggregate config
# ---------------------------------------------------------------------------


@dataclass
class OpenClawConfig:
    """Subset of the full OpenClaw config relevant to the extension workflow."""

    plugins: PluginsConfig = field(default_factory=PluginsConfig)
    skills: SkillsConfig = field(default_factory=SkillsConfig)
    raw: Dict[str, Any] = field(default_factory=dict)
