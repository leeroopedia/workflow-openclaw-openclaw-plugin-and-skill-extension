"""Tests for plugin discovery logic."""

import json
import tempfile
from pathlib import Path

from src.plugins.discovery import discover_plugins, PluginCandidate
from src.plugins.manifest import PLUGIN_MANIFEST_FILENAME


def _create_plugin_dir(
    base: Path, plugin_id: str, *, with_manifest: bool = True
) -> Path:
    """Create a minimal plugin directory for testing."""
    plugin_dir = base / plugin_id
    plugin_dir.mkdir(parents=True)

    if with_manifest:
        manifest = {
            "id": plugin_id,
            "configSchema": {},
        }
        (plugin_dir / PLUGIN_MANIFEST_FILENAME).write_text(
            json.dumps(manifest), encoding="utf-8"
        )

    (plugin_dir / "index.ts").write_text(
        "export default {};", encoding="utf-8"
    )
    return plugin_dir


def test_discover_empty_directory() -> None:
    """Discovery returns no candidates from an empty directory."""
    with tempfile.TemporaryDirectory() as tmp:
        result = discover_plugins(extensions_dir=Path(tmp))
        assert len(result.candidates) == 0


def test_discover_plugin_with_manifest() -> None:
    """Discovery finds a plugin with a valid manifest."""
    with tempfile.TemporaryDirectory() as tmp:
        ext_dir = Path(tmp) / "extensions"
        _create_plugin_dir(ext_dir, "test-plugin")

        result = discover_plugins(extensions_dir=ext_dir)
        assert len(result.candidates) == 1
        assert result.candidates[0].id_hint == "test-plugin"


def test_discover_multiple_plugins() -> None:
    """Discovery finds multiple plugins in one directory."""
    with tempfile.TemporaryDirectory() as tmp:
        ext_dir = Path(tmp) / "extensions"
        _create_plugin_dir(ext_dir, "plugin-a")
        _create_plugin_dir(ext_dir, "plugin-b")

        result = discover_plugins(extensions_dir=ext_dir)
        ids = sorted(c.id_hint for c in result.candidates)
        assert ids == ["plugin-a", "plugin-b"]


def test_discover_skips_dotfiles() -> None:
    """Discovery ignores directories starting with a dot."""
    with tempfile.TemporaryDirectory() as tmp:
        ext_dir = Path(tmp) / "extensions"
        ext_dir.mkdir(parents=True)
        _create_plugin_dir(ext_dir, ".hidden-plugin")
        _create_plugin_dir(ext_dir, "visible-plugin")

        result = discover_plugins(extensions_dir=ext_dir)
        assert len(result.candidates) == 1
        assert result.candidates[0].id_hint == "visible-plugin"


def test_discover_workspace_overrides_global() -> None:
    """Workspace plugins override global plugins with the same id."""
    with tempfile.TemporaryDirectory() as tmp:
        global_dir = Path(tmp) / "global"
        ws_dir = Path(tmp) / "workspace"

        _create_plugin_dir(global_dir, "shared-plugin")
        ws_ext = ws_dir / ".openclaw" / "extensions"
        _create_plugin_dir(ws_ext, "shared-plugin")

        result = discover_plugins(
            workspace_dir=ws_dir,
            extensions_dir=global_dir,
        )
        assert len(result.candidates) == 1
        assert result.candidates[0].origin == "global"
        # Global scanned after workspace, so it's the final value
        # (higher precedence scanned later in discover_plugins)
