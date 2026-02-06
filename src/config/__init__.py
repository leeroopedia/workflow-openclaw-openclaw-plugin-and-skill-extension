"""Configuration types and resolution for the extension workflow."""

from src.config.types import (
    PluginEntryConfig,
    PluginInstallRecord,
    PluginsConfig,
    PluginSlotsConfig,
    SkillConfig,
    SkillsConfig,
    SkillsLoadConfig,
    OpenClawConfig,
)
from src.config.resolver import (
    load_openclaw_config,
    resolve_plugins_config,
    resolve_skills_config,
    resolve_skill_entry_config,
)

__all__ = [
    "PluginEntryConfig",
    "PluginInstallRecord",
    "PluginsConfig",
    "PluginSlotsConfig",
    "SkillConfig",
    "SkillsConfig",
    "SkillsLoadConfig",
    "OpenClawConfig",
    "load_openclaw_config",
    "resolve_plugins_config",
    "resolve_skills_config",
    "resolve_skill_entry_config",
]
