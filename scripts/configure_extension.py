#!/usr/bin/env python3
"""Step 4: Configure a plugin or skill in the OpenClaw config.

Usage:
    python scripts/configure_extension.py --type plugin --id msteams --enable
    python scripts/configure_extension.py --type plugin --id msteams --set "tenantId=abc"
    python scripts/configure_extension.py --type skill --name code-review --enable
    python scripts/configure_extension.py --type skill --name code-review --env "GITHUB_TOKEN=ghp_..."
    python scripts/configure_extension.py --type plugin --id msteams --disable
    python scripts/configure_extension.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.resolver import DEFAULT_CONFIG_FILE, load_openclaw_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def configure_plugin(
    plugin_id: str,
    *,
    enable: bool = False,
    disable: bool = False,
    settings: list[str] | None = None,
    config_path: Path | None = None,
) -> None:
    """Update plugin configuration in openclaw.json.

    Args:
        plugin_id: The plugin identifier.
        enable: Set the plugin to enabled.
        disable: Set the plugin to disabled.
        settings: Key=value pairs for plugin config.
        config_path: Override config file path.
    """
    path = config_path or DEFAULT_CONFIG_FILE
    raw = _load_raw_config(path)

    plugins = raw.setdefault("plugins", {})
    entries = plugins.setdefault("entries", {})
    entry = entries.setdefault(plugin_id, {})

    if enable:
        entry["enabled"] = True
        logger.info("Enabled plugin '%s'", plugin_id)
    elif disable:
        entry["enabled"] = False
        logger.info("Disabled plugin '%s'", plugin_id)

    if settings:
        config_section = entry.setdefault("config", {})
        for setting in settings:
            if "=" not in setting:
                logger.warning("Ignoring invalid setting: %s", setting)
                continue
            key, value = setting.split("=", 1)
            config_section[key.strip()] = value.strip()
            logger.info(
                "Set plugin '%s' config: %s = %s",
                plugin_id,
                key.strip(),
                value.strip(),
            )

    _write_raw_config(path, raw)
    print(f"Plugin '{plugin_id}' configuration updated in {path}")


def configure_skill(
    skill_name: str,
    *,
    enable: bool = False,
    disable: bool = False,
    env_vars: list[str] | None = None,
    api_key: str | None = None,
    config_path: Path | None = None,
) -> None:
    """Update skill configuration in openclaw.json.

    Args:
        skill_name: The skill name.
        enable: Set the skill to enabled.
        disable: Set the skill to disabled.
        env_vars: KEY=VALUE pairs for skill env overrides.
        api_key: API key for the skill's primary env var.
        config_path: Override config file path.
    """
    path = config_path or DEFAULT_CONFIG_FILE
    raw = _load_raw_config(path)

    skills = raw.setdefault("skills", {})
    entries = skills.setdefault("entries", {})
    entry = entries.setdefault(skill_name, {})

    if enable:
        entry["enabled"] = True
        logger.info("Enabled skill '%s'", skill_name)
    elif disable:
        entry["enabled"] = False
        logger.info("Disabled skill '%s'", skill_name)

    if api_key:
        entry["apiKey"] = api_key
        logger.info("Set API key for skill '%s'", skill_name)

    if env_vars:
        env_section = entry.setdefault("env", {})
        for env_var in env_vars:
            if "=" not in env_var:
                logger.warning("Ignoring invalid env var: %s", env_var)
                continue
            key, value = env_var.split("=", 1)
            env_section[key.strip()] = value.strip()
            logger.info(
                "Set skill '%s' env: %s",
                skill_name,
                key.strip(),
            )

    _write_raw_config(path, raw)
    print(f"Skill '{skill_name}' configuration updated in {path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--type",
        required=True,
        choices=["plugin", "skill"],
        help="Extension type to configure",
    )
    parser.add_argument(
        "--id",
        type=str,
        help="Plugin ID (required for --type plugin)",
    )
    parser.add_argument(
        "--name",
        type=str,
        help="Skill name (required for --type skill)",
    )
    parser.add_argument(
        "--enable",
        action="store_true",
        help="Enable the extension",
    )
    parser.add_argument(
        "--disable",
        action="store_true",
        help="Disable the extension",
    )
    parser.add_argument(
        "--set",
        action="append",
        metavar="KEY=VALUE",
        help="Set a plugin config value (repeatable)",
    )
    parser.add_argument(
        "--env",
        action="append",
        metavar="KEY=VALUE",
        help="Set a skill env variable (repeatable)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="Set the skill's API key",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to openclaw.json (default: ~/.openclaw/openclaw.json)",
    )
    args = parser.parse_args()

    config_path = Path(args.config) if args.config else None

    if args.type == "plugin":
        if not args.id:
            parser.error("--id is required for --type plugin")
        configure_plugin(
            args.id,
            enable=args.enable,
            disable=args.disable,
            settings=args.set,
            config_path=config_path,
        )
    elif args.type == "skill":
        if not args.name:
            parser.error("--name is required for --type skill")
        configure_skill(
            args.name,
            enable=args.enable,
            disable=args.disable,
            env_vars=args.env,
            api_key=args.api_key,
            config_path=config_path,
        )

    print("\nNext step: verify the extension is loaded")
    identifier = args.id if args.type == "plugin" else args.name
    print(
        f"  python scripts/verify_extension.py "
        f"--type {args.type} --{'id' if args.type == 'plugin' else 'name'} "
        f"{identifier}"
    )


# ---------------------------------------------------------------------------
# Config file helpers
# ---------------------------------------------------------------------------


def _load_raw_config(path: Path) -> dict:
    """Load raw JSON config, returning empty dict if missing."""
    if not path.exists():
        logger.info("Config file not found, will create: %s", path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_raw_config(path: Path, data: dict) -> None:
    """Write raw JSON config to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    logger.debug("Config written to %s", path)


if __name__ == "__main__":
    main()
