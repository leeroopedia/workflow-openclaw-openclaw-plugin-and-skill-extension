"""Plugin manifest (``openclaw.plugin.json``) parsing and validation.

Every OpenClaw plugin must include a manifest file that declares its
identity, config schema, and optional metadata about registered channels,
providers, and skills.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

PLUGIN_MANIFEST_FILENAME = "openclaw.plugin.json"

REQUIRED_FIELDS = {"id", "configSchema"}


@dataclass
class PluginConfigUiHint:
    """UI rendering hint for a single config field."""

    label: Optional[str] = None
    help: Optional[str] = None
    advanced: bool = False
    sensitive: bool = False
    placeholder: Optional[str] = None


@dataclass
class PluginManifest:
    """Parsed contents of an ``openclaw.plugin.json`` file.

    Attributes:
        id: Unique plugin identifier.
        config_schema: JSON-schema-like object describing the plugin's
            configurable parameters.
        kind: Optional plugin kind (currently only ``"memory"``).
        channels: Channel IDs this plugin registers.
        providers: Provider IDs this plugin registers.
        skills: Skill directory names bundled with this plugin.
        name: Human-readable display name.
        description: Short description of the plugin.
        version: Semver version string.
        ui_hints: Per-field UI rendering hints.
    """

    id: str
    config_schema: Dict[str, Any] = field(default_factory=dict)
    kind: Optional[str] = None
    channels: List[str] = field(default_factory=list)
    providers: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    name: Optional[str] = None
    description: Optional[str] = None
    version: Optional[str] = None
    ui_hints: Dict[str, PluginConfigUiHint] = field(default_factory=dict)


def load_plugin_manifest(plugin_dir: Path) -> PluginManifest:
    """Read and validate a plugin manifest from a directory.

    Args:
        plugin_dir: Directory containing ``openclaw.plugin.json``.

    Returns:
        A validated ``PluginManifest``.

    Raises:
        FileNotFoundError: If the manifest file does not exist.
        ValueError: If required fields are missing or invalid.
    """
    manifest_path = plugin_dir / PLUGIN_MANIFEST_FILENAME
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Plugin manifest not found: {manifest_path}"
        )

    with open(manifest_path, "r", encoding="utf-8") as fh:
        data: Dict[str, Any] = json.load(fh)

    _validate_required_fields(data, manifest_path)

    ui_hints: Dict[str, PluginConfigUiHint] = {}
    for key, hint_data in (data.get("uiHints") or {}).items():
        ui_hints[key] = PluginConfigUiHint(
            label=hint_data.get("label"),
            help=hint_data.get("help"),
            advanced=hint_data.get("advanced", False),
            sensitive=hint_data.get("sensitive", False),
            placeholder=hint_data.get("placeholder"),
        )

    return PluginManifest(
        id=data["id"],
        config_schema=data.get("configSchema", {}),
        kind=data.get("kind"),
        channels=data.get("channels", []),
        providers=data.get("providers", []),
        skills=data.get("skills", []),
        name=data.get("name"),
        description=data.get("description"),
        version=data.get("version"),
        ui_hints=ui_hints,
    )


def _validate_required_fields(
    data: Dict[str, Any], path: Path
) -> None:
    """Raise ``ValueError`` if any required manifest field is missing."""
    missing = REQUIRED_FIELDS - set(data.keys())
    if missing:
        raise ValueError(
            f"Plugin manifest at {path} is missing required fields: "
            f"{', '.join(sorted(missing))}"
        )
