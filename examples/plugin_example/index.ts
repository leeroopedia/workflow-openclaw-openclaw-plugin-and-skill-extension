/**
 * Example OpenClaw plugin that registers a simple greeting tool.
 *
 * This demonstrates the minimal plugin structure:
 * 1. Export a default object with `register(api)` callback
 * 2. Use `api.registerTool()` to add tools
 * 3. Access plugin config via `api.pluginConfig`
 */

import type { OpenClawPluginApi } from "openclaw/plugin-sdk";

export default {
  id: "example-greeting",
  name: "Example Greeting Plugin",
  version: "1.0.0",

  register(api: OpenClawPluginApi) {
    const defaultName =
      (api.pluginConfig?.defaultName as string) || "World";

    api.registerTool({
      name: "greet",
      description: "Generate a friendly greeting",
      inputSchema: {
        type: "object",
        properties: {
          name: {
            type: "string",
            description: "Name to greet",
          },
        },
      },
      async execute({ name }: { name?: string }) {
        const target = name || defaultName;
        return { result: `Hello, ${target}!` };
      },
    });

    api.logger.info("Greeting plugin registered with default: %s", defaultName);
  },
};
