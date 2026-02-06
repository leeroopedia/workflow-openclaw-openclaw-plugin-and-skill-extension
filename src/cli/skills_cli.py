"""Skill CLI command handlers.

Implements the logic behind ``openclaw skills list``,
``openclaw skills info``, and ``openclaw skills check``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config.resolver import load_openclaw_config
from src.skills.discovery import SkillEntry, discover_skills
from src.skills.eligibility import should_include_skill
from src.skills.snapshot import SkillSnapshot, build_skill_snapshot

logger = logging.getLogger(__name__)


def handle_skills_list(
    *,
    config_path: Optional[Path] = None,
    workspace_dir: Optional[Path] = None,
    show_json: bool = False,
    eligible_only: bool = False,
    verbose: bool = False,
) -> List[SkillEntry]:
    """List all discovered skills and their eligibility.

    Args:
        config_path: Path to the OpenClaw config file.
        workspace_dir: Current workspace directory.
        show_json: Output as JSON.
        eligible_only: Only show eligible skills.
        verbose: Show additional details.

    Returns:
        The list of skill entries.
    """
    config = load_openclaw_config(config_path)
    discovery = discover_skills(config=config, workspace_dir=workspace_dir)
    entries = discovery.entries

    if eligible_only:
        entries = [e for e in entries if should_include_skill(e, config)]

    if show_json:
        data = [_entry_to_dict(e, config, verbose) for e in entries]
        print(json.dumps(data, indent=2))
    else:
        _print_skills_table(entries, config, verbose)

    return entries


def handle_skills_info(
    name: str,
    *,
    config_path: Optional[Path] = None,
    workspace_dir: Optional[Path] = None,
    show_json: bool = False,
) -> Optional[SkillEntry]:
    """Show detailed information about a single skill.

    Args:
        name: Skill name to look up.
        config_path: Path to the OpenClaw config file.
        workspace_dir: Current workspace directory.
        show_json: Output as JSON.

    Returns:
        The skill entry if found.
    """
    config = load_openclaw_config(config_path)
    discovery = discover_skills(config=config, workspace_dir=workspace_dir)

    entry = next((e for e in discovery.entries if e.name == name), None)
    if not entry:
        print(f"Skill '{name}' not found.")
        return None

    eligible = should_include_skill(entry, config)

    if show_json:
        data = _entry_to_dict(entry, config, verbose=True)
        data["eligible"] = eligible
        print(json.dumps(data, indent=2))
    else:
        _print_skill_detail(entry, eligible)

    return entry


def handle_skills_check(
    *,
    config_path: Optional[Path] = None,
    workspace_dir: Optional[Path] = None,
    show_json: bool = False,
) -> SkillSnapshot:
    """Build and display the skill snapshot that would be injected.

    Args:
        config_path: Path to the OpenClaw config file.
        workspace_dir: Current workspace directory.
        show_json: Output as JSON.

    Returns:
        The built skill snapshot.
    """
    config = load_openclaw_config(config_path)
    snapshot = build_skill_snapshot(
        config=config, workspace_dir=workspace_dir
    )

    if show_json:
        data = {
            "skills": [
                {"name": s.name, "primary_env": s.primary_env}
                for s in snapshot.skills
            ],
            "prompt_length": len(snapshot.prompt),
        }
        print(json.dumps(data, indent=2))
    else:
        print(f"Skills in snapshot: {len(snapshot.skills)}")
        for s in snapshot.skills:
            env_info = f" (env: {s.primary_env})" if s.primary_env else ""
            print(f"  - {s.name}{env_info}")
        print(f"\nPrompt length: {len(snapshot.prompt)} characters")

    return snapshot


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------


def _entry_to_dict(
    entry: SkillEntry,
    config: Optional[Any],
    verbose: bool = False,
) -> Dict[str, Any]:
    """Convert a SkillEntry to a serialisable dict."""
    d: Dict[str, Any] = {
        "name": entry.name,
        "origin": entry.origin,
        "eligible": should_include_skill(entry, config),
    }
    if entry.frontmatter.description:
        d["description"] = entry.frontmatter.description
    if verbose:
        d["file_path"] = entry.file_path
        d["os"] = entry.frontmatter.os
        d["requires"] = {
            "bins": entry.frontmatter.requires.bins,
            "any_bins": entry.frontmatter.requires.any_bins,
            "env": entry.frontmatter.requires.env,
            "config": entry.frontmatter.requires.config,
        }
        d["always"] = entry.frontmatter.always
        d["user_invocable"] = entry.invocation.user_invocable
    return d


def _print_skills_table(
    entries: List[SkillEntry],
    config: Optional[Any],
    verbose: bool,
) -> None:
    """Print a formatted table of skills."""
    if not entries:
        print("No skills found.")
        return

    header = f"{'Name':<25} {'Origin':<12} {'Eligible':<10}"
    if verbose:
        header += f" {'OS':<15} {'Bins':<20}"
    print(header)
    print("-" * len(header))

    for e in entries:
        eligible = "yes" if should_include_skill(e, config) else "no"
        line = f"{e.name:<25} {e.origin:<12} {eligible:<10}"
        if verbose:
            os_str = ", ".join(e.frontmatter.os) or "any"
            bins_str = ", ".join(e.frontmatter.requires.bins) or "-"
            line += f" {os_str:<15} {bins_str:<20}"
        print(line)


def _print_skill_detail(entry: SkillEntry, eligible: bool) -> None:
    """Print detailed info about a single skill."""
    print(f"Name:        {entry.name}")
    print(f"Origin:      {entry.origin}")
    print(f"File:        {entry.file_path}")
    print(f"Eligible:    {'yes' if eligible else 'no'}")
    if entry.frontmatter.description:
        print(f"Description: {entry.frontmatter.description}")
    if entry.frontmatter.os:
        print(f"OS:          {', '.join(entry.frontmatter.os)}")
    if entry.frontmatter.requires.bins:
        print(f"Bins:        {', '.join(entry.frontmatter.requires.bins)}")
    if entry.frontmatter.requires.env:
        print(f"Env:         {', '.join(entry.frontmatter.requires.env)}")
    if entry.frontmatter.primary_env:
        print(f"Primary Env: {entry.frontmatter.primary_env}")
    print(f"Always:      {'yes' if entry.frontmatter.always else 'no'}")
    print(f"Invocable:   {'yes' if entry.invocation.user_invocable else 'no'}")
