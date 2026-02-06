#!/usr/bin/env python3
"""Step 3: Create a new skill or install one from ClawHub.

Usage:
    python scripts/create_skill.py --name "code-review" --workspace ~/.openclaw/workspace
    python scripts/create_skill.py --name "code-review" --template examples/skill_example/SKILL.md
    python scripts/create_skill.py --install "code-review"
    python scripts/create_skill.py --help
"""

import argparse
import logging
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.paths import resolve_workspace_dir, resolve_skills_dir

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

DEFAULT_SKILL_TEMPLATE = """\
---
name: {name}
description: {description}
# Uncomment and adjust as needed:
# os: [macos, linux]
# requires:
#   bins: []
#   env: []
# always: false
# user-invocable: true
---

# {name}

Describe what this skill does and how the agent should use it.

## Instructions

1. When the user asks for help with {name}, follow these steps...
2. ...

## Examples

- Example input: "..."
- Expected behavior: ...
"""


def create_skill(
    name: str,
    *,
    workspace: str | None = None,
    description: str = "",
    template: str | None = None,
) -> Path:
    """Create a new skill in the workspace.

    Args:
        name: Skill name (used as the directory name).
        workspace: Workspace directory override.
        description: Short description for the frontmatter.
        template: Path to a template SKILL.md to copy.

    Returns:
        Path to the created SKILL.md file.
    """
    ws = resolve_workspace_dir(workspace)
    skill_dir = ws / "skills" / name
    skill_file = skill_dir / "SKILL.md"

    if skill_file.exists():
        logger.warning("Skill already exists at %s", skill_file)
        return skill_file

    skill_dir.mkdir(parents=True, exist_ok=True)

    if template:
        template_path = Path(template)
        if template_path.exists():
            shutil.copy2(template_path, skill_file)
            logger.info("Created skill from template: %s", skill_file)
            return skill_file
        else:
            logger.warning(
                "Template not found at %s, using default", template_path
            )

    content = DEFAULT_SKILL_TEMPLATE.format(
        name=name,
        description=description or f"Custom skill: {name}",
    )
    skill_file.write_text(content, encoding="utf-8")
    logger.info("Created new skill: %s", skill_file)
    return skill_file


def install_from_clawhub(slug: str) -> None:
    """Install a skill from ClawHub.

    This delegates to ``npx clawhub install <slug>`` which downloads
    the skill to ``~/.openclaw/skills/<slug>/SKILL.md``.

    Args:
        slug: ClawHub skill identifier.
    """
    import subprocess

    managed_dir = resolve_skills_dir()
    managed_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Installing skill '%s' from ClawHub...", slug)
    try:
        subprocess.run(
            ["npx", "clawhub", "install", slug],
            check=True,
            timeout=120,
        )
        logger.info("Skill '%s' installed to %s", slug, managed_dir)
    except FileNotFoundError:
        logger.error(
            "npx not found. Install Node.js to use ClawHub installs."
        )
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        logger.error("ClawHub install failed: %s", exc)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--name",
        type=str,
        help="Name for the new skill",
    )
    group.add_argument(
        "--install",
        type=str,
        metavar="SLUG",
        help="Install a skill from ClawHub by slug",
    )
    parser.add_argument(
        "--workspace",
        type=str,
        default=None,
        help="Workspace directory (default: ~/.openclaw/workspace)",
    )
    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="Short description for the skill",
    )
    parser.add_argument(
        "--template",
        type=str,
        default=None,
        help="Path to a template SKILL.md to copy",
    )
    args = parser.parse_args()

    if args.install:
        install_from_clawhub(args.install)
    elif args.name:
        skill_path = create_skill(
            args.name,
            workspace=args.workspace,
            description=args.description,
            template=args.template,
        )
        print(f"\nSkill created: {skill_path}")
        print("\nEdit the SKILL.md to add your instructions.")
        print()
        print("Next step: configure the skill (optional)")
        print(
            f"  python scripts/configure_extension.py "
            f"--type skill --name {args.name} --enable"
        )
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
