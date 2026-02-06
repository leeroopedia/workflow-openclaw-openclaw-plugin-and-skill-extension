"""Plugin loading pipeline.

Orchestrates the full plugin lifecycle: discover candidates, resolve
enable state, validate manifests, and build the plugin registry.

Note: In the real OpenClaw runtime, plugins are loaded as live
TypeScript/JavaScript modules via ``jiti``. This Python implementation
models the same pipeline for documentation, validation, and dry-run
purposes.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional, Set

from src.config.types import OpenClawConfig, PluginsConfig
from src.plugins.discovery import (
    PluginCandidate,
    PluginOrigin,
    discover_plugins,
)
from src.plugins.manifest import load_plugin_manifest
from src.plugins.registry import PluginRecord, PluginRegistry

logger = logging.getLogger(__name__)

# Bundled plugins that are enabled by default
BUNDLED_ENABLED_BY_DEFAULT: Set[str] = {
    "web-search",
    "memory",
}


def load_plugins(
    config: OpenClawConfig,
    workspace_dir: Optional[Path] = None,
) -> PluginRegistry:
    """Discover and load all plugins into a registry.

    This mirrors OpenClaw's ``loadOpenClawPlugins()`` function. In a
    real runtime the plugin modules would be imported and their
    ``register()`` callbacks invoked. Here we build the registry from
    manifests and config state so the workflow scripts can inspect it.

    Args:
        config: Full OpenClaw configuration (for enable/deny/allow).
        workspace_dir: The current workspace directory.

    Returns:
        A populated ``PluginRegistry``.
    """
    plugins_cfg = config.plugins
    registry = PluginRegistry()

    if not plugins_cfg.enabled:
        registry.diagnostics.append("Plugin system is disabled in config.")
        return registry

    # Discover candidates
    discovery = discover_plugins(
        workspace_dir=workspace_dir,
        extra_paths=plugins_cfg.load_paths,
    )
    registry.diagnostics.extend(discovery.diagnostics)

    selected_memory_id: Optional[str] = None

    for candidate in discovery.candidates:
        record = _process_candidate(
            candidate, plugins_cfg, selected_memory_id
        )
        registry.plugins.append(record)

        # Track memory slot
        if record.enabled and record.kind == "memory":
            selected_memory_id = record.id

    logger.info(
        "Plugin registry: %d total, %d loaded, %d disabled, %d errors",
        len(registry.plugins),
        len(registry.loaded),
        len(registry.disabled),
        len(registry.errored),
    )
    return registry


def _process_candidate(
    candidate: PluginCandidate,
    plugins_cfg: PluginsConfig,
    selected_memory_id: Optional[str],
) -> PluginRecord:
    """Process a single plugin candidate into a registry record."""
    plugin_id = candidate.id_hint
    record = PluginRecord(
        id=plugin_id,
        source=candidate.source,
        origin=candidate.origin,
        name=candidate.package_name or plugin_id,
        version=candidate.package_version,
    )

    # Read manifest if available
    root = Path(candidate.root_dir)
    try:
        manifest = load_plugin_manifest(root)
        plugin_id = manifest.id
        record.id = plugin_id
        record.name = manifest.name or record.name
        record.version = manifest.version or record.version
        record.description = manifest.description
        record.kind = manifest.kind
        record.channel_ids = manifest.channels
        record.provider_ids = manifest.providers
        record.has_config_schema = bool(manifest.config_schema)
    except (FileNotFoundError, ValueError) as exc:
        record.status = "error"
        record.error = str(exc)
        return record

    # Resolve enable state
    enabled, reason = resolve_enable_state(
        plugin_id, candidate.origin, plugins_cfg
    )

    # Check memory slot exclusivity
    if record.kind == "memory":
        mem_enabled, mem_reason = resolve_memory_slot(
            plugin_id,
            plugins_cfg.slots.memory,
            selected_memory_id,
        )
        if not mem_enabled:
            enabled = False
            reason = mem_reason

    record.enabled = enabled
    if enabled:
        record.status = "loaded"
    else:
        record.status = "disabled"
        if reason:
            record.error = reason

    return record


def resolve_enable_state(
    plugin_id: str,
    origin: PluginOrigin,
    plugins_cfg: PluginsConfig,
) -> tuple[bool, Optional[str]]:
    """Determine whether a plugin should be enabled.

    Mirrors OpenClaw's ``resolveEnableState()`` logic.

    Args:
        plugin_id: The plugin's unique identifier.
        origin: Where the plugin was discovered.
        plugins_cfg: The normalised plugins configuration.

    Returns:
        A tuple of ``(enabled, reason)`` where *reason* explains why
        a plugin is disabled (or ``None`` if enabled).
    """
    if not plugins_cfg.enabled:
        return False, "plugins disabled"

    if plugin_id in plugins_cfg.deny:
        return False, "blocked by denylist"

    if plugins_cfg.allow and plugin_id not in plugins_cfg.allow:
        return False, "not in allowlist"

    entry = plugins_cfg.entries.get(plugin_id)
    if entry:
        if entry.enabled is True:
            return True, None
        if entry.enabled is False:
            return False, "disabled in config"

    if origin == "bundled":
        if plugin_id in BUNDLED_ENABLED_BY_DEFAULT:
            return True, None
        return False, "bundled (disabled by default)"

    return True, None


def resolve_memory_slot(
    plugin_id: str,
    slot_config: Optional[str],
    selected_id: Optional[str],
) -> tuple[bool, Optional[str]]:
    """Enforce memory-slot mutual exclusivity.

    Args:
        plugin_id: The memory plugin being checked.
        slot_config: The configured memory slot value.
        selected_id: The ID of the already-selected memory plugin.

    Returns:
        ``(enabled, reason)`` tuple.
    """
    if slot_config is None:
        # No explicit slot config — first one wins
        if selected_id and selected_id != plugin_id:
            return False, f"memory slot already filled by '{selected_id}'"
        return True, None

    if slot_config == plugin_id:
        return True, None

    return False, f"memory slot set to '{slot_config}'"
