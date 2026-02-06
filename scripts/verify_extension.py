#!/usr/bin/env python3
"""Step 5: Verify that a plugin or skill is loaded and functioning.

Usage:
    python scripts/verify_extension.py --type plugin --id msteams
    python scripts/verify_extension.py --type plugin --list
    python scripts/verify_extension.py --type skill --name code-review
    python scripts/verify_extension.py --type skill --list --eligible
    python scripts/verify_extension.py --type skill --check
    python scripts/verify_extension.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.cli.plugins_cli import handle_plugins_list
from src.cli.skills_cli import handle_skills_list, handle_skills_info, handle_skills_check

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def verify_plugin(
    plugin_id: str,
    *,
    config_path: Path | None = None,
    workspace_dir: Path | None = None,
    show_json: bool = False,
) -> bool:
    """Verify a specific plugin is loaded.

    Args:
        plugin_id: The plugin to check.
        config_path: Override config file path.
        workspace_dir: Override workspace directory.
        show_json: Output as JSON.

    Returns:
        ``True`` if the plugin is loaded successfully.
    """
    registry = handle_plugins_list(
        config_path=config_path,
        workspace_dir=workspace_dir,
        show_json=False,
        enabled_only=False,
        verbose=False,
    )

    record = registry.get_plugin(plugin_id)

    if show_json:
        if record:
            data = {
                "id": record.id,
                "status": record.status,
                "enabled": record.enabled,
                "version": record.version,
                "error": record.error,
            }
        else:
            data = {"id": plugin_id, "status": "not_found"}
        print(json.dumps(data, indent=2))
    else:
        if record:
            print(f"\nPlugin: {record.id}")
            print(f"  Status:  {record.status}")
            print(f"  Enabled: {'yes' if record.enabled else 'no'}")
            if record.version:
                print(f"  Version: {record.version}")
            if record.error:
                print(f"  Error:   {record.error}")
            if record.tool_names:
                print(f"  Tools:   {', '.join(record.tool_names)}")
            if record.channel_ids:
                print(f"  Channels: {', '.join(record.channel_ids)}")
        else:
            print(f"\nPlugin '{plugin_id}' not found.")
            print("  Ensure it is installed in ~/.openclaw/extensions/")

    return record is not None and record.status == "loaded"


def verify_skill(
    skill_name: str,
    *,
    config_path: Path | None = None,
    workspace_dir: Path | None = None,
    show_json: bool = False,
) -> bool:
    """Verify a specific skill is eligible.

    Args:
        skill_name: The skill to check.
        config_path: Override config file path.
        workspace_dir: Override workspace directory.
        show_json: Output as JSON.

    Returns:
        ``True`` if the skill is found and eligible.
    """
    entry = handle_skills_info(
        skill_name,
        config_path=config_path,
        workspace_dir=workspace_dir,
        show_json=show_json,
    )
    return entry is not None


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--type",
        required=True,
        choices=["plugin", "skill"],
        help="Extension type to verify",
    )
    parser.add_argument(
        "--id",
        type=str,
        help="Plugin ID to verify",
    )
    parser.add_argument(
        "--name",
        type=str,
        help="Skill name to verify",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all extensions of the given type",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="(Skills only) Build and display the skill snapshot",
    )
    parser.add_argument(
        "--eligible",
        action="store_true",
        help="Only show eligible/loaded extensions",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="show_json",
        help="Output as JSON",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show additional details",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to openclaw.json",
    )
    parser.add_argument(
        "--workspace",
        type=str,
        default=None,
        help="Workspace directory",
    )
    args = parser.parse_args()

    config_path = Path(args.config) if args.config else None
    workspace_dir = Path(args.workspace) if args.workspace else None

    if args.type == "plugin":
        if args.list:
            handle_plugins_list(
                config_path=config_path,
                workspace_dir=workspace_dir,
                show_json=args.show_json,
                enabled_only=args.eligible,
                verbose=args.verbose,
            )
        elif args.id:
            ok = verify_plugin(
                args.id,
                config_path=config_path,
                workspace_dir=workspace_dir,
                show_json=args.show_json,
            )
            sys.exit(0 if ok else 1)
        else:
            parser.error("--id or --list required for --type plugin")

    elif args.type == "skill":
        if args.check:
            handle_skills_check(
                config_path=config_path,
                workspace_dir=workspace_dir,
                show_json=args.show_json,
            )
        elif args.list:
            handle_skills_list(
                config_path=config_path,
                workspace_dir=workspace_dir,
                show_json=args.show_json,
                eligible_only=args.eligible,
                verbose=args.verbose,
            )
        elif args.name:
            ok = verify_skill(
                args.name,
                config_path=config_path,
                workspace_dir=workspace_dir,
                show_json=args.show_json,
            )
            sys.exit(0 if ok else 1)
        else:
            parser.error("--name, --list, or --check required for --type skill")


if __name__ == "__main__":
    main()
