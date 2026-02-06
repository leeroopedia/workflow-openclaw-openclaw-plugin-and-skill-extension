"""Path resolution and safety utilities.

Mirrors OpenClaw's path-handling conventions: tilde expansion, traversal
prevention, and standard directory defaults.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional

DEFAULT_CONFIG_DIR = Path.home() / ".openclaw"
DEFAULT_EXTENSIONS_DIR = DEFAULT_CONFIG_DIR / "extensions"
DEFAULT_SKILLS_DIR = DEFAULT_CONFIG_DIR / "skills"
DEFAULT_WORKSPACE_DIR = DEFAULT_CONFIG_DIR / "workspace"


def resolve_user_path(raw: str) -> Path:
    """Expand ``~`` and environment variables, then resolve to absolute.

    Args:
        raw: A user-supplied path string.

    Returns:
        An absolute ``Path``.
    """
    expanded = os.path.expanduser(os.path.expandvars(raw))
    return Path(expanded).resolve()


def is_path_inside(child: Path, parent: Path) -> bool:
    """Return ``True`` if *child* is inside *parent* (no traversal escape).

    Args:
        child: The path to check.
        parent: The directory that should contain *child*.

    Returns:
        ``True`` when the resolved *child* starts with the resolved *parent*.
    """
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def safe_dir_name(raw: str) -> str:
    """Sanitise a string for use as a directory name.

    Replaces any character that is not alphanumeric, dash, or underscore
    with an underscore.

    Args:
        raw: Unsanitised name.

    Returns:
        A filesystem-safe directory name.
    """
    return re.sub(r"[^a-zA-Z0-9_-]", "_", raw).strip("_") or "unnamed"


def resolve_extensions_dir(override: Optional[str] = None) -> Path:
    """Resolve the extensions installation directory.

    Args:
        override: An explicit path. Falls back to ``~/.openclaw/extensions``.

    Returns:
        Resolved absolute path.
    """
    if override:
        return resolve_user_path(override)
    env = os.environ.get("OPENCLAW_EXTENSIONS_DIR")
    if env:
        return resolve_user_path(env)
    return DEFAULT_EXTENSIONS_DIR


def resolve_skills_dir(override: Optional[str] = None) -> Path:
    """Resolve the managed skills directory.

    Args:
        override: An explicit path. Falls back to ``~/.openclaw/skills``.

    Returns:
        Resolved absolute path.
    """
    if override:
        return resolve_user_path(override)
    return DEFAULT_SKILLS_DIR


def resolve_workspace_dir(override: Optional[str] = None) -> Path:
    """Resolve the workspace directory.

    Args:
        override: An explicit path. Falls back to ``~/.openclaw/workspace``.

    Returns:
        Resolved absolute path.
    """
    if override:
        return resolve_user_path(override)
    env = os.environ.get("OPENCLAW_WORKSPACE_DIR")
    if env:
        return resolve_user_path(env)
    return DEFAULT_WORKSPACE_DIR
