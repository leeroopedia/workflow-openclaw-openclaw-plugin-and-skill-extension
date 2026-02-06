"""Skill system: discovery, eligibility checking, and snapshot building."""

from src.skills.frontmatter import SkillFrontmatter, parse_skill_frontmatter
from src.skills.discovery import SkillEntry, discover_skills
from src.skills.eligibility import should_include_skill
from src.skills.snapshot import SkillSnapshot, build_skill_snapshot

__all__ = [
    "SkillFrontmatter",
    "parse_skill_frontmatter",
    "SkillEntry",
    "discover_skills",
    "should_include_skill",
    "SkillSnapshot",
    "build_skill_snapshot",
]
