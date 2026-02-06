"""Tests for skill eligibility checking."""

from src.config.types import OpenClawConfig, SkillConfig, SkillsConfig
from src.skills.discovery import SkillEntry
from src.skills.eligibility import should_include_skill
from src.skills.frontmatter import (
    SkillFrontmatter,
    SkillInvocationPolicy,
    SkillRequirements,
)


def _make_entry(
    name: str = "test-skill",
    origin: str = "workspace",
    **kwargs,
) -> SkillEntry:
    """Create a SkillEntry for testing."""
    fm = SkillFrontmatter(name=name, **kwargs)
    return SkillEntry(
        name=name,
        file_path=f"/fake/skills/{name}/SKILL.md",
        origin=origin,
        frontmatter=fm,
        invocation=fm.invocation,
    )


def test_eligible_by_default() -> None:
    """A workspace skill with no requirements is eligible."""
    entry = _make_entry()
    assert should_include_skill(entry) is True


def test_disabled_in_config() -> None:
    """A skill explicitly disabled in config is not eligible."""
    entry = _make_entry()
    config = OpenClawConfig(
        skills=SkillsConfig(
            entries={"test-skill": SkillConfig(enabled=False)}
        )
    )
    assert should_include_skill(entry, config) is False


def test_always_flag_bypasses_checks() -> None:
    """A skill with always=True is included even without required bins."""
    entry = _make_entry(
        always=True,
        requires=SkillRequirements(bins=["nonexistent-binary-xyz"]),
    )
    assert should_include_skill(entry) is True


def test_missing_binary_excludes() -> None:
    """A skill requiring a missing binary is not eligible."""
    entry = _make_entry(
        requires=SkillRequirements(bins=["nonexistent-binary-xyz"]),
    )
    assert should_include_skill(entry) is False


def test_any_bins_with_common_binary() -> None:
    """A skill with any_bins passes if at least one exists."""
    # "sh" should exist on any POSIX system
    entry = _make_entry(
        requires=SkillRequirements(
            any_bins=["nonexistent-binary-xyz", "sh"]
        ),
    )
    assert should_include_skill(entry) is True


def test_any_bins_all_missing() -> None:
    """A skill with any_bins fails if none exist."""
    entry = _make_entry(
        requires=SkillRequirements(
            any_bins=["nonexistent-a", "nonexistent-b"]
        ),
    )
    assert should_include_skill(entry) is False


def test_env_var_from_config() -> None:
    """A required env var can be satisfied by skill config env."""
    entry = _make_entry(
        requires=SkillRequirements(env=["MY_SECRET_KEY"]),
    )
    config = OpenClawConfig(
        skills=SkillsConfig(
            entries={
                "test-skill": SkillConfig(
                    env={"MY_SECRET_KEY": "secret-value"}
                )
            }
        )
    )
    assert should_include_skill(entry, config) is True


def test_env_var_from_api_key() -> None:
    """A required env var matching primary_env is satisfied by api_key."""
    entry = _make_entry(
        primary_env="MY_API_KEY",
        requires=SkillRequirements(env=["MY_API_KEY"]),
    )
    config = OpenClawConfig(
        skills=SkillsConfig(
            entries={
                "test-skill": SkillConfig(api_key="key-123")
            }
        )
    )
    assert should_include_skill(entry, config) is True


def test_bundled_not_in_allowlist() -> None:
    """A bundled skill not in allow_bundled is excluded."""
    entry = _make_entry(origin="bundled")
    config = OpenClawConfig(
        skills=SkillsConfig(allow_bundled=["other-skill"])
    )
    assert should_include_skill(entry, config) is False


def test_bundled_wildcard_allows_all() -> None:
    """Bundled skills pass when allow_bundled contains '*'."""
    entry = _make_entry(origin="bundled")
    config = OpenClawConfig(
        skills=SkillsConfig(allow_bundled=["*"])
    )
    assert should_include_skill(entry, config) is True
