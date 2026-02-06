"""Skill snapshot building for agent context injection.

Builds the final prompt text and metadata that gets injected into
the agent's system prompt when a conversation starts.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from src.config.types import OpenClawConfig
from src.skills.discovery import SkillEntry, discover_skills
from src.skills.eligibility import should_include_skill

logger = logging.getLogger(__name__)


@dataclass
class SkillSnapshotEntry:
    """A single skill included in the snapshot.

    Attributes:
        name: Skill name.
        primary_env: Primary env var (for display / key mapping).
    """

    name: str
    primary_env: Optional[str] = None


@dataclass
class SkillSnapshot:
    """The assembled skill context ready for prompt injection.

    Attributes:
        prompt: Formatted prompt text to inject into the system prompt.
        skills: Metadata about each included skill.
    """

    prompt: str = ""
    skills: List[SkillSnapshotEntry] = field(default_factory=list)


def build_skill_snapshot(
    config: Optional[OpenClawConfig] = None,
    workspace_dir: Optional[Path] = None,
    entries: Optional[List[SkillEntry]] = None,
    skill_filter: Optional[List[str]] = None,
) -> SkillSnapshot:
    """Build a skill snapshot for the current workspace.

    Discovers all skills, filters by eligibility, and formats the
    prompt text.

    Args:
        config: OpenClaw configuration.
        workspace_dir: The workspace root.
        entries: Pre-discovered entries (skips discovery if provided).
        skill_filter: Only include skills with these names.

    Returns:
        A ``SkillSnapshot`` ready for prompt injection.
    """
    if entries is None:
        discovery = discover_skills(
            config=config,
            workspace_dir=workspace_dir,
        )
        entries = discovery.entries

    # Filter eligible skills
    eligible = [
        e
        for e in entries
        if should_include_skill(e, config)
        and (skill_filter is None or e.name in skill_filter)
    ]

    # Exclude skills that disable model invocation
    prompt_entries = [
        e
        for e in eligible
        if not e.invocation.disable_model_invocation
    ]

    prompt = _format_skills_prompt(prompt_entries)

    snapshot_skills = [
        SkillSnapshotEntry(
            name=e.name,
            primary_env=e.frontmatter.primary_env,
        )
        for e in eligible
    ]

    logger.info(
        "Skill snapshot: %d eligible, %d in prompt",
        len(eligible),
        len(prompt_entries),
    )
    return SkillSnapshot(prompt=prompt, skills=snapshot_skills)


def _format_skills_prompt(entries: List[SkillEntry]) -> str:
    """Format skill entries into a prompt-ready string.

    Each skill is rendered as a section with its name, description,
    and the body from the SKILL.md file.
    """
    if not entries:
        return ""

    sections: List[str] = []
    for entry in entries:
        # Read the body (post-frontmatter) from the file
        body = _read_skill_body(entry.file_path)
        desc = entry.frontmatter.description
        header = f"## Skill: {entry.name}"
        if desc:
            header += f"\n{desc}"
        section = f"{header}\n\n{body}" if body else header
        sections.append(section)

    return "\n\n---\n\n".join(sections)


def _read_skill_body(file_path: str) -> str:
    """Read the markdown body from a SKILL.md file."""
    try:
        text = Path(file_path).read_text(encoding="utf-8")
    except OSError:
        return ""

    if not text.startswith("---"):
        return text.strip()
    parts = text.split("---", 2)
    if len(parts) >= 3:
        return parts[2].strip()
    return ""
