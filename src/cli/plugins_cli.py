"""Plugin CLI command handlers.

Implements the logic behind ``openclaw plugins list``,
``openclaw plugins install``, ``openclaw plugins enable``, and
``openclaw plugins disable``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from src.config.resolver import load_openclaw_config
from src.config.types import OpenClawConfig
from src.plugins.installer import InstallPluginResult, install_plugin
from src.plugins.loader import load_plugins
from src.plugins.registry import PluginRecord, PluginRegistry

logger = logging.getLogger(__name__)


def handle_plugins_list(
    *,
    config_path: Optional[Path] = None,
    workspace_dir: Optional[Path] = None,
    show_json: bool = False,
    enabled_only: bool = False,
    verbose: bool = False,
) -> PluginRegistry:
    """List all discovered plugins and their status.

    Args:
        config_path: Path to the OpenClaw config file.
        workspace_dir: Current workspace directory.
        show_json: Output as JSON.
        enabled_only: Only show enabled/loaded plugins.
        verbose: Show additional details.

    Returns:
        The full plugin registry.
    """
    config = load_openclaw_config(config_path)
    registry = load_plugins(config, workspace_dir)

    plugins = registry.loaded if enabled_only else registry.plugins

    if show_json:
        data = [_record_to_dict(p, verbose) for p in plugins]
        print(json.dumps(data, indent=2))
    else:
        _print_plugins_table(plugins, verbose)

    return registry


def handle_plugins_install(
    *,
    spec: Optional[str] = None,
    path: Optional[str] = None,
    archive: Optional[str] = None,
    extensions_dir: Optional[str] = None,
    dry_run: bool = False,
) -> InstallPluginResult:
    """Install a plugin from a supported source.

    Args:
        spec: npm package specifier.
        path: Local directory path.
        archive: Archive file path.
        extensions_dir: Target extensions directory.
        dry_run: Validate only without writing.

    Returns:
        The installation result.
    """
    result = install_plugin(
        spec=spec,
        path=path,
        archive=archive,
        extensions_dir=extensions_dir,
        dry_run=dry_run,
    )

    if result.ok:
        logger.info(
            "Plugin '%s' installed successfully at %s (version: %s)",
            result.plugin_id,
            result.target_dir,
            result.version or "unknown",
        )
    else:
        logger.error("Plugin installation failed: %s", result.error)

    return result


def handle_plugins_enable(
    plugin_id: str,
    config: OpenClawConfig,
) -> Dict[str, Any]:
    """Enable a plugin in the configuration.

    Args:
        plugin_id: The plugin to enable.
        config: Current OpenClaw config.

    Returns:
        A dict with ``enabled`` (bool) and ``reason`` (optional str).
    """
    if not config.plugins.enabled:
        return {"enabled": False, "reason": "plugins disabled in config"}

    if plugin_id in config.plugins.deny:
        return {"enabled": False, "reason": "blocked by denylist"}

    # Update the entry
    if plugin_id not in config.plugins.entries:
        from src.config.types import PluginEntryConfig
        config.plugins.entries[plugin_id] = PluginEntryConfig(enabled=True)
    else:
        config.plugins.entries[plugin_id].enabled = True

    # Ensure allowlisted
    if config.plugins.allow and plugin_id not in config.plugins.allow:
        config.plugins.allow.append(plugin_id)

    logger.info("Plugin '%s' enabled in config", plugin_id)
    return {"enabled": True, "reason": None}


def handle_plugins_disable(
    plugin_id: str,
    config: OpenClawConfig,
) -> Dict[str, Any]:
    """Disable a plugin in the configuration.

    Args:
        plugin_id: The plugin to disable.
        config: Current OpenClaw config.

    Returns:
        A dict with ``enabled=False`` and ``reason``.
    """
    if plugin_id not in config.plugins.entries:
        from src.config.types import PluginEntryConfig
        config.plugins.entries[plugin_id] = PluginEntryConfig(enabled=False)
    else:
        config.plugins.entries[plugin_id].enabled = False

    logger.info("Plugin '%s' disabled in config", plugin_id)
    return {"enabled": False, "reason": "disabled by user"}


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------


def _record_to_dict(record: PluginRecord, verbose: bool) -> Dict[str, Any]:
    """Convert a PluginRecord to a serialisable dict."""
    d: Dict[str, Any] = {
        "id": record.id,
        "name": record.name,
        "status": record.status,
        "enabled": record.enabled,
        "origin": record.origin,
    }
    if record.version:
        d["version"] = record.version
    if record.error:
        d["error"] = record.error
    if verbose:
        d["source"] = record.source
        d["kind"] = record.kind
        d["tools"] = record.tool_names
        d["channels"] = record.channel_ids
        d["providers"] = record.provider_ids
    return d


def _print_plugins_table(
    plugins: list[PluginRecord], verbose: bool
) -> None:
    """Print a formatted table of plugins to stdout."""
    if not plugins:
        print("No plugins found.")
        return

    header = f"{'ID':<25} {'Status':<10} {'Version':<12} {'Origin':<10}"
    if verbose:
        header += f" {'Tools':<20} {'Channels':<15}"
    print(header)
    print("-" * len(header))

    for p in plugins:
        line = f"{p.id:<25} {p.status:<10} {(p.version or '-'):<12} {p.origin:<10}"
        if verbose:
            tools = ", ".join(p.tool_names) or "-"
            channels = ", ".join(p.channel_ids) or "-"
            line += f" {tools:<20} {channels:<15}"
        print(line)
