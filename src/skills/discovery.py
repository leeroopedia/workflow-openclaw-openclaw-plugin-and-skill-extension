"""Skill discovery and loading from multiple directories.

Skills are ``SKILL.md`` files found in a directory hierarchy. Each skill
lives in its own subdirectory:

    skills/
        code-review/
            SKILL.md
        web-search/
            SKILL.md

Discovery follows a precedence order: workspace > managed > bundled > extra.
When the same skill name appears in multiple locations, the highest
precedence source wins.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Literal, Optional

from src.config.types import OpenClawConfig
from src.skills.frontmatter import (
    SkillFrontmatter,
    SkillInvocationPolicy,
    parse_skill_file,
)
from src.utils.paths import (
    resolve_skills_dir,
    resolve_user_path,
    resolve_workspace_dir,
)

logger = logging.getLogger(__name__)

SKILL_FILENAME = "SKILL.md"

SkillOrigin = Literal["bundled", "managed", "workspace", "extra", "plugin"]


@dataclass
class SkillEntry:
    """A single discovered skill with parsed metadata.

    Attributes:
        name: Skill name (usually the directory name).
        file_path: Absolute path to the ``SKILL.md`` file.
        origin: Where the skill was found.
        frontmatter: Parsed YAML frontmatter.
        invocation: Invocation policy from frontmatter.
    """

    name: str
    file_path: str
    origin: SkillOrigin
    frontmatter: SkillFrontmatter = field(default_factory=SkillFrontmatter)
    invocation: SkillInvocationPolicy = field(
        default_factory=SkillInvocationPolicy
    )


@dataclass
class SkillDiscoveryResult:
    """Aggregated results of skill discovery."""

    entries: List[SkillEntry] = field(default_factory=list)
    diagnostics: List[str] = field(default_factory=list)


def discover_skills(
    config: Optional[OpenClawConfig] = None,
    workspace_dir: Optional[Path] = None,
    managed_dir: Optional[Path] = None,
    bundled_dir: Optional[Path] = None,
) -> SkillDiscoveryResult:
    """Scan all known locations for skill entries.

    Precedence (highest wins): workspace > managed > bundled > extra.

    Args:
        config: OpenClaw config (for extra dirs).
        workspace_dir: The workspace root.
        managed_dir: Override the managed skills directory.
        bundled_dir: Override the bundled skills directory.

    Returns:
        A ``SkillDiscoveryResult`` with merged entries and diagnostics.
    """
    result = SkillDiscoveryResult()
    merged: Dict[str, SkillEntry] = {}

    extra_dirs = (
        config.skills.load.extra_dirs if config else []
    )

    # 1. Extra dirs (lowest precedence)
    for raw_dir in extra_dirs:
        path = resolve_user_path(raw_dir)
        if path.is_dir():
            _scan_skills_dir(path, "extra", merged, result)

    # 2. Bundled skills
    if bundled_dir and bundled_dir.is_dir():
        _scan_skills_dir(bundled_dir, "bundled", merged, result)

    # 3. Managed skills (~/.openclaw/skills/)
    managed = managed_dir or resolve_skills_dir()
    if managed.is_dir():
        _scan_skills_dir(managed, "managed", merged, result)

    # 4. Workspace skills (highest precedence)
    ws = workspace_dir or resolve_workspace_dir()
    ws_skills = ws / "skills"
    if ws_skills.is_dir():
        _scan_skills_dir(ws_skills, "workspace", merged, result)

    result.entries = list(merged.values())
    logger.info(
        "Discovered %d skill(s) with %d diagnostic(s)",
        len(result.entries),
        len(result.diagnostics),
    )
    return result


def _scan_skills_dir(
    directory: Path,
    origin: SkillOrigin,
    merged: Dict[str, SkillEntry],
    result: SkillDiscoveryResult,
) -> None:
    """Scan a single directory for SKILL.md files."""
    for child in sorted(directory.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue

        skill_file = child / SKILL_FILENAME
        if not skill_file.exists():
            continue

        try:
            frontmatter = parse_skill_file(skill_file)
        except Exception as exc:
            result.diagnostics.append(
                f"Failed to parse {skill_file}: {exc}"
            )
            continue

        name = frontmatter.name or child.name

        if name in merged:
            result.diagnostics.append(
                f"Skill '{name}' from {origin} overrides "
                f"earlier candidate from {merged[name].origin}"
            )

        merged[name] = SkillEntry(
            name=name,
            file_path=str(skill_file),
            origin=origin,
            frontmatter=frontmatter,
            invocation=frontmatter.invocation,
        )
