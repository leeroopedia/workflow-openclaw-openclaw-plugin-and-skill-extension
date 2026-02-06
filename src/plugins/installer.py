"""Plugin installation from npm, local path, or archive.

Handles the full installation flow: download/copy the plugin source,
validate its manifest, install npm dependencies, and record the install
in the OpenClaw configuration.
"""

from __future__ import annotations

import json
import logging
import shutil
import tarfile
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timezone

from src.plugins.manifest import (
    PLUGIN_MANIFEST_FILENAME,
    PluginManifest,
    load_plugin_manifest,
)
from src.utils.paths import (
    is_path_inside,
    resolve_extensions_dir,
    safe_dir_name,
)
from src.utils.subprocess_utils import run_npm_install, run_npm_pack

logger = logging.getLogger(__name__)


@dataclass
class InstallPluginResult:
    """Result of a plugin installation attempt.

    Attributes:
        ok: Whether the installation succeeded.
        plugin_id: The plugin's unique identifier (from manifest).
        target_dir: Where the plugin was installed on disk.
        version: Version string if available.
        extensions: List of entry-point files.
        error: Human-readable error message on failure.
    """

    ok: bool
    plugin_id: str = ""
    target_dir: str = ""
    version: Optional[str] = None
    extensions: List[str] = field(default_factory=list)
    error: Optional[str] = None


def install_plugin(
    *,
    spec: Optional[str] = None,
    path: Optional[str] = None,
    archive: Optional[str] = None,
    extensions_dir: Optional[str] = None,
    dry_run: bool = False,
) -> InstallPluginResult:
    """Install a plugin from one of the supported sources.

    Exactly one of *spec*, *path*, or *archive* must be provided.

    Args:
        spec: npm package specifier (e.g. ``@openclaw/msteams``).
        path: Path to a local plugin directory.
        archive: Path to a ``.tgz`` or ``.zip`` archive.
        extensions_dir: Override the target extensions directory.
        dry_run: Validate only — do not write files.

    Returns:
        An ``InstallPluginResult`` describing what happened.
    """
    sources = [s for s in (spec, path, archive) if s is not None]
    if len(sources) != 1:
        return InstallPluginResult(
            ok=False,
            error="Exactly one of spec, path, or archive must be provided.",
        )

    target_base = resolve_extensions_dir(extensions_dir)

    if spec:
        return _install_from_npm(spec, target_base, dry_run)
    elif path:
        return _install_from_path(Path(path), target_base, dry_run)
    else:
        assert archive is not None
        return _install_from_archive(Path(archive), target_base, dry_run)


# ---------------------------------------------------------------------------
# npm-based installation
# ---------------------------------------------------------------------------


def _install_from_npm(
    spec: str, target_base: Path, dry_run: bool
) -> InstallPluginResult:
    """Download via ``npm pack`` and install."""
    logger.info("Installing plugin from npm: %s", spec)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        try:
            tarball = run_npm_pack(spec, output_dir=tmp_path)
        except Exception as exc:
            return InstallPluginResult(
                ok=False, error=f"npm pack failed: {exc}"
            )

        return _install_from_archive(tarball, target_base, dry_run)


# ---------------------------------------------------------------------------
# Local path installation
# ---------------------------------------------------------------------------


def _install_from_path(
    source: Path, target_base: Path, dry_run: bool
) -> InstallPluginResult:
    """Copy a local plugin directory into the extensions folder."""
    source = source.resolve()
    if not source.is_dir():
        return InstallPluginResult(
            ok=False,
            error=f"Source path is not a directory: {source}",
        )

    return _install_from_package_dir(source, target_base, dry_run, "path")


# ---------------------------------------------------------------------------
# Archive installation
# ---------------------------------------------------------------------------


def _install_from_archive(
    archive_path: Path, target_base: Path, dry_run: bool
) -> InstallPluginResult:
    """Extract an archive and install its contents."""
    archive_path = archive_path.resolve()
    if not archive_path.exists():
        return InstallPluginResult(
            ok=False,
            error=f"Archive not found: {archive_path}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        try:
            if archive_path.suffix in (".tgz", ".gz"):
                with tarfile.open(archive_path, "r:gz") as tar:
                    tar.extractall(tmp_path)
            else:
                return InstallPluginResult(
                    ok=False,
                    error=f"Unsupported archive format: {archive_path.suffix}",
                )
        except Exception as exc:
            return InstallPluginResult(
                ok=False, error=f"Archive extraction failed: {exc}"
            )

        # npm pack extracts to a "package/" subdirectory
        package_dir = tmp_path / "package"
        if not package_dir.is_dir():
            # Fall back to the first directory in the archive
            dirs = [d for d in tmp_path.iterdir() if d.is_dir()]
            if dirs:
                package_dir = dirs[0]
            else:
                package_dir = tmp_path

        return _install_from_package_dir(
            package_dir, target_base, dry_run, "archive"
        )


# ---------------------------------------------------------------------------
# Core installation logic
# ---------------------------------------------------------------------------


def _install_from_package_dir(
    source_dir: Path,
    target_base: Path,
    dry_run: bool,
    source_type: str,
) -> InstallPluginResult:
    """Validate and install a plugin from a resolved package directory.

    Steps:
        1. Validate the manifest exists and contains required fields.
        2. Read package.json for entry points.
        3. Copy files to the target directory.
        4. Run ``npm install --omit=dev`` if there are dependencies.
    """
    # Validate manifest
    try:
        manifest = load_plugin_manifest(source_dir)
    except (FileNotFoundError, ValueError) as exc:
        return InstallPluginResult(ok=False, error=str(exc))

    plugin_id = manifest.id
    target_dir = target_base / safe_dir_name(plugin_id)

    # Read extensions list from package.json
    extensions = _read_extensions_list(source_dir)

    if dry_run:
        logger.info(
            "[DRY RUN] Would install plugin '%s' to %s",
            plugin_id,
            target_dir,
        )
        return InstallPluginResult(
            ok=True,
            plugin_id=plugin_id,
            target_dir=str(target_dir),
            version=manifest.version,
            extensions=extensions,
        )

    # Copy to target
    target_base.mkdir(parents=True, exist_ok=True)
    if target_dir.exists():
        logger.info("Removing existing plugin directory: %s", target_dir)
        shutil.rmtree(target_dir)

    shutil.copytree(source_dir, target_dir)
    logger.info("Copied plugin source to %s", target_dir)

    # Install npm dependencies if package.json has dependencies
    pkg_json = target_dir / "package.json"
    if pkg_json.exists():
        try:
            with open(pkg_json, "r", encoding="utf-8") as fh:
                pkg_data = json.load(fh)
            if pkg_data.get("dependencies"):
                run_npm_install(target_dir)
        except Exception as exc:
            logger.warning("npm install failed (non-fatal): %s", exc)

    return InstallPluginResult(
        ok=True,
        plugin_id=plugin_id,
        target_dir=str(target_dir),
        version=manifest.version,
        extensions=extensions,
    )


def _read_extensions_list(plugin_dir: Path) -> List[str]:
    """Read the ``openclaw.extensions`` array from ``package.json``."""
    pkg_json = plugin_dir / "package.json"
    if not pkg_json.exists():
        return []
    try:
        with open(pkg_json, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        exts = data.get("openclaw", {}).get("extensions", [])
        return exts if isinstance(exts, list) else []
    except (json.JSONDecodeError, KeyError):
        return []
