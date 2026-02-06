"""Plugin discovery across multiple directories.

Scans configured locations for plugin candidates — directories that
contain an ``openclaw.plugin.json`` manifest or a ``package.json`` with
an ``openclaw.extensions`` array.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from src.plugins.manifest import PLUGIN_MANIFEST_FILENAME
from src.utils.paths import resolve_user_path, resolve_extensions_dir

logger = logging.getLogger(__name__)

PluginOrigin = Literal["bundled", "global", "workspace", "config"]

ENTRY_EXTENSIONS = {".ts", ".js", ".mts", ".cts", ".mjs", ".cjs"}


@dataclass
class PluginCandidate:
    """A potential plugin discovered on disk.

    Attributes:
        id_hint: Identifier derived from the directory or package name.
        source: Resolved path to the plugin entry file.
        root_dir: Root directory of the plugin package.
        origin: How this plugin was found (bundled, global, workspace, config).
        package_name: npm package name from ``package.json`` if available.
        package_version: Version from ``package.json``.
    """

    id_hint: str
    source: str
    root_dir: str
    origin: PluginOrigin
    package_name: Optional[str] = None
    package_version: Optional[str] = None


@dataclass
class PluginDiscoveryResult:
    """Aggregated results of plugin discovery."""

    candidates: List[PluginCandidate] = field(default_factory=list)
    diagnostics: List[str] = field(default_factory=list)


def discover_plugins(
    workspace_dir: Optional[Path] = None,
    extra_paths: Optional[List[str]] = None,
    extensions_dir: Optional[Path] = None,
) -> PluginDiscoveryResult:
    """Scan all known locations for plugin candidates.

    Discovery order (later sources can override earlier ones):

    1. Extra paths from ``config.plugins.load.paths``
    2. Workspace extensions: ``<workspace>/.openclaw/extensions/``
    3. Global extensions: ``~/.openclaw/extensions/``

    Args:
        workspace_dir: The current workspace root directory.
        extra_paths: Additional directories to scan (from config).
        extensions_dir: Override the global extensions directory.

    Returns:
        A ``PluginDiscoveryResult`` containing candidates and diagnostics.
    """
    result = PluginDiscoveryResult()
    seen_ids: Dict[str, PluginCandidate] = {}

    # 1. Extra config paths
    for raw_path in extra_paths or []:
        path = resolve_user_path(raw_path)
        if path.is_dir():
            _scan_directory(path, "config", result, seen_ids)
        else:
            result.diagnostics.append(
                f"Extra path does not exist or is not a directory: {path}"
            )

    # 2. Workspace extensions
    if workspace_dir:
        ws_ext = workspace_dir / ".openclaw" / "extensions"
        if ws_ext.is_dir():
            _scan_directory(ws_ext, "workspace", result, seen_ids)

    # 3. Global extensions
    global_ext = extensions_dir or resolve_extensions_dir()
    if global_ext.is_dir():
        _scan_directory(global_ext, "global", result, seen_ids)

    logger.info(
        "Discovered %d plugin candidate(s) with %d diagnostic(s)",
        len(result.candidates),
        len(result.diagnostics),
    )
    return result


def _scan_directory(
    directory: Path,
    origin: PluginOrigin,
    result: PluginDiscoveryResult,
    seen: Dict[str, PluginCandidate],
) -> None:
    """Scan a single directory for plugin candidates."""
    if not directory.is_dir():
        return

    for child in sorted(directory.iterdir()):
        if child.name.startswith("."):
            continue

        if child.is_dir():
            candidate = _try_resolve_candidate(child, origin)
            if candidate:
                # Higher-precedence origin wins
                if candidate.id_hint in seen:
                    result.diagnostics.append(
                        f"Plugin '{candidate.id_hint}' from {origin} "
                        f"overrides earlier candidate from "
                        f"{seen[candidate.id_hint].origin}"
                    )
                seen[candidate.id_hint] = candidate
                result.candidates = list(seen.values())

        elif child.is_file() and child.suffix in ENTRY_EXTENSIONS:
            if child.suffix == ".ts" and child.name.endswith(".d.ts"):
                continue
            candidate = PluginCandidate(
                id_hint=child.stem,
                source=str(child),
                root_dir=str(directory),
                origin=origin,
            )
            seen[candidate.id_hint] = candidate
            result.candidates = list(seen.values())


def _try_resolve_candidate(
    plugin_dir: Path,
    origin: PluginOrigin,
) -> Optional[PluginCandidate]:
    """Attempt to identify a plugin candidate from a directory.

    Checks for ``openclaw.plugin.json`` or ``package.json`` with
    ``openclaw.extensions``.
    """
    manifest_path = plugin_dir / PLUGIN_MANIFEST_FILENAME
    package_json_path = plugin_dir / "package.json"

    id_hint = plugin_dir.name
    package_name: Optional[str] = None
    package_version: Optional[str] = None
    source: Optional[str] = None

    # Read package.json if present
    if package_json_path.exists():
        try:
            with open(package_json_path, "r", encoding="utf-8") as fh:
                pkg: Dict[str, Any] = json.load(fh)
            package_name = pkg.get("name")
            package_version = pkg.get("version")
            if package_name:
                # Use scoped name without scope for id_hint
                id_hint = package_name.split("/")[-1]

            extensions = pkg.get("openclaw", {}).get("extensions", [])
            if extensions and isinstance(extensions, list):
                source = str(plugin_dir / extensions[0])
        except (json.JSONDecodeError, KeyError):
            pass

    # Manifest-based detection
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as fh:
                manifest_data: Dict[str, Any] = json.load(fh)
            id_hint = manifest_data.get("id", id_hint)
        except (json.JSONDecodeError, KeyError):
            pass

    # Fallback: look for index.{ts,js,...}
    if not source:
        for ext in (".ts", ".js", ".mjs", ".cjs"):
            index_file = plugin_dir / f"index{ext}"
            if index_file.exists():
                source = str(index_file)
                break

    if not source and not manifest_path.exists():
        return None

    return PluginCandidate(
        id_hint=id_hint,
        source=source or str(plugin_dir),
        root_dir=str(plugin_dir),
        origin=origin,
        package_name=package_name,
        package_version=package_version,
    )
