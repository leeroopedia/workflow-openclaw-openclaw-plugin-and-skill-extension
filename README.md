# OpenClaw Plugin and Skill Extension Workflow

> Extend OpenClaw's capabilities by installing plugins (new channels, tools, services) and creating or installing skills (agent prompt-based abilities).

## Overview

### What is this?

OpenClaw is an AI agent gateway that connects to messaging platforms. Out of the box it supports several channels and tools, but sometimes you need more. This workflow covers the two extension mechanisms — **plugins** and **skills** — that let you add new functionality without modifying the core codebase.

### Why use this?

Without extensions, adding a new messaging platform or custom tool requires forking and modifying OpenClaw itself. Plugins and skills provide a clean boundary: plugins handle gateway-level code (new channels, RPC methods, background services), while skills handle agent-level prompt instructions (domain knowledge, specialized behavior). Together they let you tailor an OpenClaw deployment to your exact needs.

### When to use this?

Use this workflow when the built-in capabilities of OpenClaw do not cover a specific need:

- **Use a plugin** when adding a new channel (e.g., Microsoft Teams, Matrix), a custom tool that executes code, a background service, or new gateway RPC endpoints.
- **Use a skill** when extending the agent's knowledge, adding prompt-based abilities (e.g., code review patterns, domain expertise), or teaching the agent how to use existing tools in new ways.
- **Use both** when a plugin provides a tool and a skill provides instructions for that tool.

**Example use cases:**
- Adding Microsoft Teams as a messaging channel (plugin)
- Teaching the agent to review pull requests with a specific checklist (skill)
- Integrating a voice calling service (plugin + skill)
- Adding memory/RAG capabilities via a custom provider (plugin with memory slot)

---

## Quick Start

### Prerequisites

- Python 3.10+
- OpenClaw installed and running (see [OpenClaw docs](https://docs.openclaw.ai))

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-openclaw-openclaw-plugin-and-skill-extension.git
cd workflow-openclaw-openclaw-plugin-and-skill-extension
pip install -r requirements.txt
```

### Basic Usage

```bash
# Step 1: Decide what kind of extension you need
python scripts/identify_extension_type.py --need "add Microsoft Teams channel"

# Step 2: Install a plugin
python scripts/install_plugin.py --spec "@openclaw/msteams" --extensions-dir ~/.openclaw/extensions

# Step 3: Create a skill
python scripts/create_skill.py --name "code-review" --workspace ~/.openclaw/workspace

# Step 4: Configure the extension
python scripts/configure_extension.py --type plugin --id msteams --set "tenantId=your-tenant-id"

# Step 5: Verify everything is loaded
python scripts/verify_extension.py --type plugin --id msteams
python scripts/verify_extension.py --type skill --name code-review
```

---

## Project Structure

```
workflow-openclaw-openclaw-plugin-and-skill-extension/
├── README.md
├── requirements.txt
├── config/
│   └── defaults.yaml              # Default configuration values
├── src/
│   ├── __init__.py
│   ├── plugins/
│   │   ├── __init__.py
│   │   ├── discovery.py           # Plugin discovery across directories
│   │   ├── installer.py           # Plugin installation from npm/path/archive
│   │   ├── loader.py              # Plugin loading and registry building
│   │   ├── manifest.py            # Plugin manifest parsing/validation
│   │   └── registry.py            # Plugin registry types and operations
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── discovery.py           # Skill discovery and loading
│   │   ├── eligibility.py         # Skill eligibility checking
│   │   ├── frontmatter.py         # SKILL.md YAML frontmatter parsing
│   │   └── snapshot.py            # Skill snapshot building for agent context
│   ├── config/
│   │   ├── __init__.py
│   │   ├── types.py               # Configuration type definitions
│   │   └── resolver.py            # Config resolution and validation
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── plugins_cli.py         # Plugin CLI command handlers
│   │   └── skills_cli.py          # Skill CLI command handlers
│   └── utils/
│       ├── __init__.py
│       ├── paths.py               # Path resolution and safety
│       └── subprocess_utils.py    # Safe subprocess execution
├── scripts/
│   ├── identify_extension_type.py # Step 1: Decide plugin vs skill
│   ├── install_plugin.py          # Step 2: Install a plugin
│   ├── create_skill.py            # Step 3: Create or install a skill
│   ├── configure_extension.py     # Step 4: Configure plugin/skill
│   └── verify_extension.py        # Step 5: Verify extension status
├── examples/
│   ├── plugin_example/
│   │   ├── openclaw.plugin.json   # Example plugin manifest
│   │   ├── package.json           # Example plugin package.json
│   │   └── index.ts               # Example plugin entry point
│   └── skill_example/
│       └── SKILL.md               # Example skill file
├── tests/
│   ├── test_plugin_discovery.py
│   ├── test_skill_eligibility.py
│   └── test_config_resolver.py
└── .gitignore
```

**Why this structure?**

This is an **extensibility/plugin system** workflow. The structure mirrors the OpenClaw source architecture with clean separation between plugins (gateway-level code extensions) and skills (agent-level prompt extensions). Each concern — discovery, installation, loading, configuration — gets its own module. The `scripts/` directory maps 1:1 to the five workflow steps, making it easy to run any step independently.

---

## Configuration

The workflow reads OpenClaw configuration from `~/.openclaw/openclaw.json`. Extension-specific sections:

### Plugin Configuration

```json
{
  "plugins": {
    "enabled": true,
    "allow": [],
    "deny": [],
    "entries": {
      "msteams": {
        "enabled": true,
        "config": {
          "tenantId": "your-tenant-id"
        }
      }
    },
    "slots": {
      "memory": "mem0"
    }
  }
}
```

### Skill Configuration

```json
{
  "skills": {
    "allowBundled": ["*"],
    "entries": {
      "code-review": {
        "enabled": true,
        "env": {
          "GITHUB_TOKEN": "ghp_..."
        }
      }
    },
    "load": {
      "extraDirs": ["/path/to/custom/skills"]
    }
  }
}
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `plugins.enabled` | Master switch for the plugin system | `true` |
| `plugins.allow` | Allowlist of plugin IDs (empty = allow all) | `[]` |
| `plugins.deny` | Denylist of plugin IDs | `[]` |
| `plugins.slots.memory` | Which plugin owns the memory slot | `null` |
| `skills.allowBundled` | Which bundled skills to enable | `["*"]` |
| `skills.load.extraDirs` | Additional directories to scan for skills | `[]` |
| `skills.entries.<name>.enabled` | Enable/disable a specific skill | `true` |
| `skills.entries.<name>.apiKey` | API key for the skill's primary env var | `null` |

---

## Detailed Usage

### Step 1: Identify Extension Type

Before creating anything, determine whether you need a plugin, a skill, or both.

```bash
# Interactive decision helper
python scripts/identify_extension_type.py --need "voice calling"

# The script analyzes your requirement and recommends:
#   Plugin: if it needs gateway-level code (channels, services, RPC)
#   Skill:  if it's prompt-based (instructions, knowledge, behavior)
#   Both:   if a tool needs code AND the agent needs instructions
```

**Decision matrix:**

| Need | Extension Type |
|------|---------------|
| New messaging platform | Plugin |
| Custom code-execution tool | Plugin |
| Background service | Plugin |
| Agent behavior customization | Skill |
| Domain knowledge injection | Skill |
| Tool + usage instructions | Plugin + Skill |

### Step 2: Install a Plugin

```bash
# From npm registry
python scripts/install_plugin.py --spec "@openclaw/msteams"

# From local directory
python scripts/install_plugin.py --path ./my-plugin

# From archive
python scripts/install_plugin.py --archive ./plugin.tar.gz

# Dry run (validate without installing)
python scripts/install_plugin.py --spec "@openclaw/msteams" --dry-run
```

### Step 3: Create or Install a Skill

```bash
# Install from ClawHub
python scripts/create_skill.py --install "code-review"

# Create a new skill from scratch
python scripts/create_skill.py --name "my-skill" --workspace ~/.openclaw/workspace

# Create with template
python scripts/create_skill.py --name "my-skill" --template examples/skill_example/SKILL.md
```

### Step 4: Configure the Extension

```bash
# Configure a plugin
python scripts/configure_extension.py --type plugin --id msteams \
  --set "tenantId=abc" --set "clientId=def"

# Configure a skill
python scripts/configure_extension.py --type skill --name code-review \
  --enable --env "GITHUB_TOKEN=ghp_..."

# Enable/disable
python scripts/configure_extension.py --type plugin --id msteams --enable
python scripts/configure_extension.py --type plugin --id msteams --disable
```

### Step 5: Verify the Extension

```bash
# Check a specific plugin
python scripts/verify_extension.py --type plugin --id msteams

# Check a specific skill
python scripts/verify_extension.py --type skill --name code-review

# List all plugins
python scripts/verify_extension.py --type plugin --list

# List all eligible skills
python scripts/verify_extension.py --type skill --list --eligible

# JSON output
python scripts/verify_extension.py --type plugin --list --json
```

---

## Extension Architecture

### Plugin System

Plugins are npm packages with an `openclaw.plugin.json` manifest. When loaded, the gateway calls the plugin's `register()` function, passing an API object that allows registering:

- **Tools**: Custom tools the agent can call
- **Channels**: New messaging platform adapters
- **Providers**: LLM provider integrations
- **Hooks**: Event handlers (before/after tool calls, message received, etc.)
- **Services**: Background services running alongside the gateway
- **CLI Commands**: Extensions to the `openclaw` CLI
- **Gateway Methods**: Custom RPC endpoints

**Plugin lifecycle:** Discovery -> Manifest validation -> Enable-state resolution -> Module loading -> Registration -> Ready

### Skill System

Skills are SKILL.md files with YAML frontmatter and markdown instructions. They are loaded into the agent's system prompt, extending its capabilities without any code.

**Skill frontmatter fields:**
- `name`, `description`: Identification
- `os`: Required operating systems
- `requires.bins`: Required binaries
- `requires.env`: Required environment variables
- `requires.config`: Required config paths
- `always`: Always include regardless of eligibility
- `install`: Auto-install instructions for dependencies

**Skill lifecycle:** Discovery -> Frontmatter parsing -> Eligibility checking -> Prompt injection -> Ready

### Precedence Rules

Both plugins and skills follow a precedence hierarchy. When the same name appears in multiple locations, the highest-precedence source wins:

1. **Workspace** (highest) — `<workspace>/skills/` or `<workspace>/.openclaw/extensions/`
2. **Managed** — `~/.openclaw/skills/` or `~/.openclaw/extensions/`
3. **Bundled** — Built-in with OpenClaw distribution
4. **Extra** (lowest) — Additional directories from config

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project uses standard Python conventions:
- Type hints on all public function signatures
- Docstrings following Google style
- `logging` module for structured output

---

## References

- [OpenClaw Repository](https://github.com/openclaw/openclaw)
- [Plugin Guide](https://docs.openclaw.ai/plugin)
- [Skills Documentation](https://docs.openclaw.ai/tools/skills)
- [Creating Skills](https://docs.openclaw.ai/tools/creating-skills)
- [ClawHub](https://docs.openclaw.ai/tools/clawhub)

---

## License

MIT
