"""Plugin system: discovery, installation, loading, and registry."""

from src.plugins.manifest import PluginManifest, load_plugin_manifest
from src.plugins.discovery import PluginCandidate, discover_plugins
from src.plugins.installer import InstallPluginResult, install_plugin
from src.plugins.registry import PluginRecord, PluginRegistry
from src.plugins.loader import load_plugins

__all__ = [
    "PluginManifest",
    "load_plugin_manifest",
    "PluginCandidate",
    "discover_plugins",
    "InstallPluginResult",
    "install_plugin",
    "PluginRecord",
    "PluginRegistry",
    "load_plugins",
]
