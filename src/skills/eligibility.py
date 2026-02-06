"""Skill eligibility checking.

Determines whether a discovered skill should be included in the agent's
context based on its requirements (OS, binaries, env vars, config paths)
and the user's configuration.
"""

from __future__ import annotations

import logging
import os
import platform
import shutil
from typing import List, Optional

from src.config.types import OpenClawConfig, SkillConfig
from src.skills.discovery import SkillEntry

logger = logging.getLogger(__name__)


def should_include_skill(
    entry: SkillEntry,
    config: Optional[OpenClawConfig] = None,
) -> bool:
    """Determine if a skill should be loaded into the agent context.

    Mirrors OpenClaw's ``shouldIncludeSkill()`` logic. Checks are
    evaluated in order; the first failing check returns ``False``.

    Args:
        entry: The skill entry with parsed frontmatter.
        config: OpenClaw config for per-skill overrides.

    Returns:
        ``True`` if the skill is eligible and should be included.
    """
    fm = entry.frontmatter
    skill_key = fm.skill_key or entry.name
    skill_config = _resolve_skill_config(config, skill_key)

    # 1. Explicitly disabled in config
    if skill_config and skill_config.enabled is False:
        logger.debug("Skill '%s' disabled in config", entry.name)
        return False

    # 2. Bundled allowlist
    if not _is_bundled_allowed(entry, config):
        logger.debug(
            "Skill '%s' not in bundled allowlist", entry.name
        )
        return False

    # 3. OS requirements
    if fm.os and not _check_os(fm.os):
        logger.debug(
            "Skill '%s' requires OS %s, current is %s",
            entry.name,
            fm.os,
            _current_platform(),
        )
        return False

    # 4. "always" flag — skip remaining checks
    if fm.always:
        return True

    # 5. Required binaries (all must exist)
    if fm.requires.bins and not _check_all_bins(fm.requires.bins):
        logger.debug(
            "Skill '%s' requires binaries %s (not all found)",
            entry.name,
            fm.requires.bins,
        )
        return False

    # 6. Any-of binaries (at least one)
    if fm.requires.any_bins and not _check_any_bins(fm.requires.any_bins):
        logger.debug(
            "Skill '%s' requires any of %s (none found)",
            entry.name,
            fm.requires.any_bins,
        )
        return False

    # 7. Required environment variables
    if fm.requires.env and not _check_env_vars(
        fm.requires.env, fm.primary_env, skill_config
    ):
        logger.debug(
            "Skill '%s' requires env vars %s (not all set)",
            entry.name,
            fm.requires.env,
        )
        return False

    # 8. Required config paths
    if fm.requires.config and not _check_config_paths(
        fm.requires.config, config
    ):
        logger.debug(
            "Skill '%s' requires config paths %s (not all truthy)",
            entry.name,
            fm.requires.config,
        )
        return False

    return True


# ---------------------------------------------------------------------------
# Check helpers
# ---------------------------------------------------------------------------


def _current_platform() -> str:
    """Map ``platform.system()`` to OpenClaw platform names."""
    sys = platform.system().lower()
    if sys == "darwin":
        return "macos"
    return sys  # "linux", "windows"


def _check_os(required: List[str]) -> bool:
    """Return ``True`` if the current OS is in *required*."""
    current = _current_platform()
    return current in required


def _check_all_bins(bins: List[str]) -> bool:
    """Return ``True`` if all listed binaries exist on PATH."""
    return all(shutil.which(b) is not None for b in bins)


def _check_any_bins(bins: List[str]) -> bool:
    """Return ``True`` if at least one listed binary exists on PATH."""
    return any(shutil.which(b) is not None for b in bins)


def _check_env_vars(
    required: List[str],
    primary_env: Optional[str],
    skill_config: Optional[SkillConfig],
) -> bool:
    """Return ``True`` if all required env vars are set.

    A variable is considered set if:
    - It exists in ``os.environ``, or
    - It's provided in ``skill_config.env``, or
    - It matches ``primary_env`` and ``skill_config.api_key`` is set.
    """
    for var in required:
        if os.environ.get(var):
            continue
        if skill_config and var in skill_config.env:
            continue
        if (
            skill_config
            and skill_config.api_key
            and primary_env == var
        ):
            continue
        return False
    return True


def _check_config_paths(
    paths: List[str],
    config: Optional[OpenClawConfig],
) -> bool:
    """Return ``True`` if all config paths resolve to truthy values."""
    if not config:
        return False
    for path in paths:
        if not _is_config_path_truthy(config, path):
            return False
    return True


def _is_config_path_truthy(config: OpenClawConfig, path: str) -> bool:
    """Walk a dotted path into the raw config dict."""
    parts = path.split(".")
    current = config.raw
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return False
    return bool(current)


def _resolve_skill_config(
    config: Optional[OpenClawConfig],
    skill_key: str,
) -> Optional[SkillConfig]:
    """Look up per-skill config."""
    if not config:
        return None
    return config.skills.entries.get(skill_key)


def _is_bundled_allowed(
    entry: SkillEntry,
    config: Optional[OpenClawConfig],
) -> bool:
    """Check if a bundled skill is in the allow list.

    Non-bundled skills always pass this check. Bundled skills must
    match ``skills.allowBundled`` (``["*"]`` means allow all).
    """
    if entry.origin != "bundled":
        return True
    if not config:
        return True
    allow = config.skills.allow_bundled
    if "*" in allow:
        return True
    return entry.name in allow
