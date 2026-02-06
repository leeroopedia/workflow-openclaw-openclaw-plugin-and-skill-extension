#!/usr/bin/env python3
"""Step 1: Identify whether you need a plugin, a skill, or both.

Usage:
    python scripts/identify_extension_type.py --need "add Microsoft Teams channel"
    python scripts/identify_extension_type.py --interactive
    python scripts/identify_extension_type.py --help
"""

import argparse
import logging
import sys
from typing import List, Literal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

ExtensionType = Literal["plugin", "skill", "both"]

# Keyword-based heuristics for classification
PLUGIN_KEYWORDS = [
    "channel", "platform", "messaging", "teams", "matrix", "slack",
    "discord", "telegram", "whatsapp", "signal", "voice", "call",
    "service", "background", "rpc", "endpoint", "provider", "llm",
    "gateway", "http", "webhook", "api",
]

SKILL_KEYWORDS = [
    "knowledge", "instruction", "prompt", "behavior", "review",
    "domain", "expertise", "teach", "learn", "pattern", "checklist",
    "guide", "workflow", "template", "memory", "search",
]

BOTH_KEYWORDS = [
    "tool", "custom tool", "integration", "action",
]


def classify_need(description: str) -> ExtensionType:
    """Classify a user's need into an extension type.

    Uses keyword matching to recommend plugin, skill, or both.

    Args:
        description: Free-text description of what the user needs.

    Returns:
        ``"plugin"``, ``"skill"``, or ``"both"``.
    """
    desc_lower = description.lower()

    plugin_score = sum(1 for kw in PLUGIN_KEYWORDS if kw in desc_lower)
    skill_score = sum(1 for kw in SKILL_KEYWORDS if kw in desc_lower)
    both_score = sum(1 for kw in BOTH_KEYWORDS if kw in desc_lower)

    if both_score > 0 and plugin_score > 0 and skill_score > 0:
        return "both"
    if plugin_score > skill_score:
        return "plugin"
    if skill_score > plugin_score:
        return "skill"
    if both_score > 0:
        return "both"
    # Default to skill (lower complexity)
    return "skill"


def print_recommendation(need: str, ext_type: ExtensionType) -> None:
    """Print a formatted recommendation to stdout."""
    print(f"\nNeed: {need}")
    print(f"Recommended extension type: {ext_type.upper()}\n")

    if ext_type == "plugin":
        print("Plugins are for gateway-level code extensions:")
        print("  - New messaging channels (Teams, Matrix, etc.)")
        print("  - Custom tools that execute code")
        print("  - Background services and RPC endpoints")
        print("  - LLM provider integrations")
        print()
        print("Next step:")
        print("  python scripts/install_plugin.py --spec <package-name>")
        print("  python scripts/install_plugin.py --path ./my-plugin")

    elif ext_type == "skill":
        print("Skills are for agent-level prompt extensions:")
        print("  - Domain knowledge injection")
        print("  - Agent behavior customization")
        print("  - Tool usage instructions")
        print("  - Code review patterns, checklists, etc.")
        print()
        print("Next step:")
        print("  python scripts/create_skill.py --name <skill-name>")
        print("  python scripts/create_skill.py --install <clawhub-slug>")

    else:  # both
        print("Your need likely requires both a plugin and a skill:")
        print("  - Plugin: provides the tool/channel/service code")
        print("  - Skill: teaches the agent how to use it")
        print()
        print("Next steps:")
        print("  1. python scripts/install_plugin.py --spec <package>")
        print("  2. python scripts/create_skill.py --name <skill-name>")


def run_interactive() -> None:
    """Run an interactive questionnaire to classify the need."""
    print("OpenClaw Extension Type Identifier")
    print("=" * 40)
    print()

    questions = [
        ("Does your extension need to run code on the gateway? (y/n): ",
         "plugin"),
        ("Does it add a new messaging channel? (y/n): ",
         "plugin"),
        ("Does it need to modify agent behavior via prompts? (y/n): ",
         "skill"),
        ("Does it teach the agent new knowledge? (y/n): ",
         "skill"),
    ]

    plugin_score = 0
    skill_score = 0

    for question, weight in questions:
        answer = input(question).strip().lower()
        if answer in ("y", "yes"):
            if weight == "plugin":
                plugin_score += 1
            else:
                skill_score += 1

    if plugin_score > 0 and skill_score > 0:
        ext_type: ExtensionType = "both"
    elif plugin_score > skill_score:
        ext_type = "plugin"
    elif skill_score > plugin_score:
        ext_type = "skill"
    else:
        ext_type = "skill"

    print_recommendation("(interactive)", ext_type)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--need",
        type=str,
        help="Free-text description of what you need",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run an interactive questionnaire",
    )
    args = parser.parse_args()

    if args.interactive:
        run_interactive()
    elif args.need:
        ext_type = classify_need(args.need)
        print_recommendation(args.need, ext_type)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
