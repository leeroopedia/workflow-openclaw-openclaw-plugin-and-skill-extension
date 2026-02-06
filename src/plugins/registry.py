"""Plugin registry types and operations.

The registry holds the full inventory of loaded plugins and their
registrations (tools, hooks, channels, providers, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.plugins.discovery import PluginOrigin


@dataclass
class PluginRecord:
    """Describes a single loaded (or failed) plugin.

    Attributes:
        id: Unique plugin identifier from the manifest.
        name: Human-readable display name.
        version: Semver version from the manifest or package.json.
        description: Short description.
        kind: Plugin kind (e.g. ``"memory"``).
        source: Path to the plugin entry file.
        origin: How the plugin was discovered.
        enabled: Whether the plugin is active.
        status: ``"loaded"``, ``"disabled"``, or ``"error"``.
        error: Error message if status is ``"error"``.
        tool_names: Names of tools registered by this plugin.
        channel_ids: Channel IDs registered by this plugin.
        provider_ids: Provider IDs registered by this plugin.
        hook_count: Number of hooks registered.
        service_count: Number of background services.
        has_config_schema: Whether the plugin declares a config schema.
    """

    id: str
    name: str = ""
    version: Optional[str] = None
    description: Optional[str] = None
    kind: Optional[str] = None
    source: str = ""
    origin: PluginOrigin = "global"
    enabled: bool = False
    status: str = "disabled"  # "loaded" | "disabled" | "error"
    error: Optional[str] = None
    tool_names: List[str] = field(default_factory=list)
    channel_ids: List[str] = field(default_factory=list)
    provider_ids: List[str] = field(default_factory=list)
    hook_count: int = 0
    service_count: int = 0
    has_config_schema: bool = False


@dataclass
class PluginRegistry:
    """The aggregated result of loading all plugins.

    Attributes:
        plugins: All plugin records (loaded, disabled, and errored).
        diagnostics: Informational messages from the loading process.
    """

    plugins: List[PluginRecord] = field(default_factory=list)
    diagnostics: List[str] = field(default_factory=list)

    @property
    def loaded(self) -> List[PluginRecord]:
        """Plugins with status ``"loaded"``."""
        return [p for p in self.plugins if p.status == "loaded"]

    @property
    def disabled(self) -> List[PluginRecord]:
        """Plugins with status ``"disabled"``."""
        return [p for p in self.plugins if p.status == "disabled"]

    @property
    def errored(self) -> List[PluginRecord]:
        """Plugins with status ``"error"``."""
        return [p for p in self.plugins if p.status == "error"]

    @property
    def all_tool_names(self) -> List[str]:
        """Flat list of all tool names from loaded plugins."""
        names: List[str] = []
        for p in self.loaded:
            names.extend(p.tool_names)
        return names

    @property
    def all_channel_ids(self) -> List[str]:
        """Flat list of all channel IDs from loaded plugins."""
        ids: List[str] = []
        for p in self.loaded:
            ids.extend(p.channel_ids)
        return ids

    def get_plugin(self, plugin_id: str) -> Optional[PluginRecord]:
        """Look up a plugin by ID.

        Args:
            plugin_id: The plugin's unique identifier.

        Returns:
            The ``PluginRecord`` or ``None``.
        """
        for p in self.plugins:
            if p.id == plugin_id:
                return p
        return None

    def summary(self) -> Dict[str, Any]:
        """Return a JSON-serialisable summary of the registry."""
        return {
            "total": len(self.plugins),
            "loaded": len(self.loaded),
            "disabled": len(self.disabled),
            "errored": len(self.errored),
            "tools": self.all_tool_names,
            "channels": self.all_channel_ids,
            "diagnostics": self.diagnostics,
        }
