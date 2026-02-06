"""SKILL.md YAML frontmatter parsing.

Skill files are markdown documents with an optional YAML frontmatter
block delimited by ``---``. The frontmatter declares metadata such as
the skill name, description, OS requirements, binary dependencies,
environment variable requirements, and auto-install instructions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class SkillInstallSpec:
    """Describes how to install a skill dependency.

    Attributes:
        kind: Package manager or method (brew, node, go, uv, download).
        label: Human-readable label for the install step.
        bins: Binaries that this install provides.
        os: Operating systems this install applies to.
        formula: Homebrew formula name.
        package: Node/Go/UV package specifier.
        url: Download URL for ``kind="download"``.
    """

    kind: str = "node"
    label: Optional[str] = None
    bins: List[str] = field(default_factory=list)
    os: List[str] = field(default_factory=list)
    formula: Optional[str] = None
    package: Optional[str] = None
    url: Optional[str] = None


@dataclass
class SkillRequirements:
    """Binary, env var, and config requirements for a skill.

    Attributes:
        bins: All listed binaries must be available.
        any_bins: At least one of these binaries must be available.
        env: All listed environment variables must be set.
        config: All listed config paths must be truthy.
    """

    bins: List[str] = field(default_factory=list)
    any_bins: List[str] = field(default_factory=list)
    env: List[str] = field(default_factory=list)
    config: List[str] = field(default_factory=list)


@dataclass
class SkillInvocationPolicy:
    """Controls how a skill can be invoked.

    Attributes:
        user_invocable: Whether the user can invoke via slash command.
        disable_model_invocation: Whether to exclude from model prompts.
    """

    user_invocable: bool = True
    disable_model_invocation: bool = False


@dataclass
class SkillFrontmatter:
    """Parsed YAML frontmatter from a SKILL.md file.

    Attributes:
        name: Skill display name.
        description: Short description of the skill.
        always: If ``True``, always include regardless of eligibility.
        skill_key: Override key for config lookups.
        primary_env: Primary environment variable (for api_key fallback).
        emoji: Display emoji.
        homepage: URL for more information.
        os: Required operating systems.
        requires: Binary, env, and config requirements.
        install: Dependency install instructions.
        invocation: Invocation policy (user/model).
        command_name: Slash-command name override.
        raw: The complete raw frontmatter dict.
    """

    name: str = ""
    description: str = ""
    always: bool = False
    skill_key: Optional[str] = None
    primary_env: Optional[str] = None
    emoji: Optional[str] = None
    homepage: Optional[str] = None
    os: List[str] = field(default_factory=list)
    requires: SkillRequirements = field(default_factory=SkillRequirements)
    install: List[SkillInstallSpec] = field(default_factory=list)
    invocation: SkillInvocationPolicy = field(
        default_factory=SkillInvocationPolicy
    )
    command_name: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)


def parse_skill_frontmatter(text: str) -> SkillFrontmatter:
    """Extract and parse YAML frontmatter from a SKILL.md file.

    Args:
        text: Full file contents including the ``---`` delimiters.

    Returns:
        A ``SkillFrontmatter`` with all recognised fields populated.
        Unrecognised fields are preserved in ``raw``.
    """
    data = _extract_yaml(text)
    if not data:
        return SkillFrontmatter(raw={})

    requires_raw = data.get("requires") or {}
    requires = SkillRequirements(
        bins=requires_raw.get("bins", []),
        any_bins=requires_raw.get("anyBins", []),
        env=requires_raw.get("env", []),
        config=requires_raw.get("config", []),
    )

    install_specs: List[SkillInstallSpec] = []
    for inst in data.get("install") or []:
        if isinstance(inst, dict):
            install_specs.append(
                SkillInstallSpec(
                    kind=inst.get("kind", "node"),
                    label=inst.get("label"),
                    bins=inst.get("bins", []),
                    os=inst.get("os", []),
                    formula=inst.get("formula"),
                    package=inst.get("package"),
                    url=inst.get("url"),
                )
            )

    invocation = SkillInvocationPolicy(
        user_invocable=data.get("user-invocable", True),
        disable_model_invocation=data.get("disable-model-invocation", False),
    )

    return SkillFrontmatter(
        name=data.get("name", ""),
        description=data.get("description", ""),
        always=data.get("always", False),
        skill_key=data.get("skillKey"),
        primary_env=data.get("primaryEnv"),
        emoji=data.get("emoji"),
        homepage=data.get("homepage"),
        os=data.get("os", []),
        requires=requires,
        install=install_specs,
        invocation=invocation,
        command_name=data.get("command-name"),
        raw=data,
    )


def parse_skill_file(path: Path) -> SkillFrontmatter:
    """Read a SKILL.md file and return parsed frontmatter.

    Args:
        path: Path to the ``SKILL.md`` file.

    Returns:
        Parsed frontmatter.
    """
    text = path.read_text(encoding="utf-8")
    fm = parse_skill_frontmatter(text)
    if not fm.name:
        fm.name = path.parent.name
    return fm


def get_skill_body(text: str) -> str:
    """Extract the markdown body (after frontmatter) from a SKILL.md.

    Args:
        text: Full file contents.

    Returns:
        The body text after the closing ``---``.
    """
    if not text.startswith("---"):
        return text
    parts = text.split("---", 2)
    if len(parts) >= 3:
        return parts[2].strip()
    return text


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _extract_yaml(text: str) -> Dict[str, Any]:
    """Parse YAML from ``---``-delimited frontmatter."""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        data = yaml.safe_load(parts[1])
        return data if isinstance(data, dict) else {}
    except yaml.YAMLError as exc:
        logger.warning("Failed to parse SKILL.md frontmatter: %s", exc)
        return {}
