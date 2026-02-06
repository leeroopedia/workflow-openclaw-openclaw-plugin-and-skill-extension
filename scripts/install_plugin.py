#!/usr/bin/env python3
"""Step 2: Install a plugin from npm, a local path, or an archive.

Usage:
    python scripts/install_plugin.py --spec "@openclaw/msteams"
    python scripts/install_plugin.py --path ./my-plugin
    python scripts/install_plugin.py --archive ./plugin.tar.gz
    python scripts/install_plugin.py --spec "@openclaw/msteams" --dry-run
    python scripts/install_plugin.py --help
"""

import argparse
import logging
import sys

# Ensure the project root is on the path
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.plugins.installer import install_plugin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        "--spec",
        type=str,
        help="npm package specifier (e.g. @openclaw/msteams)",
    )
    source_group.add_argument(
        "--path",
        type=str,
        help="Path to a local plugin directory",
    )
    source_group.add_argument(
        "--archive",
        type=str,
        help="Path to a .tgz or .zip archive",
    )
    parser.add_argument(
        "--extensions-dir",
        type=str,
        default=None,
        help="Target extensions directory (default: ~/.openclaw/extensions)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate without installing",
    )
    args = parser.parse_args()

    logger.info("Starting plugin installation...")

    result = install_plugin(
        spec=args.spec,
        path=args.path,
        archive=args.archive,
        extensions_dir=args.extensions_dir,
        dry_run=args.dry_run,
    )

    if result.ok:
        prefix = "[DRY RUN] " if args.dry_run else ""
        print(f"\n{prefix}Plugin installed successfully!")
        print(f"  ID:        {result.plugin_id}")
        print(f"  Directory: {result.target_dir}")
        print(f"  Version:   {result.version or 'unknown'}")
        if result.extensions:
            print(f"  Entry points: {', '.join(result.extensions)}")
        print()
        print("Next step: configure the plugin")
        print(
            f"  python scripts/configure_extension.py "
            f"--type plugin --id {result.plugin_id} --enable"
        )
    else:
        print(f"\nInstallation failed: {result.error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
