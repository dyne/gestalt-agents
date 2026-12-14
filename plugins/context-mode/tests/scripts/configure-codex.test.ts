import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { afterEach, describe, expect, it } from "vitest";
import {
  configureCodexIntegration,
  reconcileCodexHooks,
  reconcileCodexToml,
} from "../../scripts/configure-codex.mjs";

const temporaryDirectories: string[] = [];
const pluginId = "context-mode@dyne-gestalt-agents";

async function fixture() {
  const root = await mkdtemp(join(tmpdir(), "context mode configure "));
  temporaryDirectories.push(root);
  const codexHome = join(root, "Codex home");
  const gestaltHome = join(root, "Gestalt home");
  const pluginRoot = join(root, "plugin cache", "context-mode", "2.5.1");
  mkdirSync(join(pluginRoot, "hooks"), { recursive: true });
  mkdirSync(gestaltHome, { recursive: true });
  writeFileSync(join(pluginRoot, "package.json"), JSON.stringify({ version: "2.5.1" }));
  writeFileSync(join(pluginRoot, "start.mjs"), "// MCP server\n");
  writeFileSync(join(pluginRoot, "hooks", "runtime-hook.mjs"), "// hook\n");
  return { codexHome, gestaltHome, pluginRoot };
}

afterEach(async () => {
  const { rm } = await import("node:fs/promises");
  await Promise.all(temporaryDirectories.splice(0).map((path) => rm(path, { recursive: true })));
});

describe("Codex context-mode integration configurator", () => {
  it("executes encoded hook paths and forwards event, stdin and exit through the native shell", async () => {
    const paths = await fixture();
    const launcher = join(paths.pluginRoot, "hook ü & ' literal.mjs");
    writeFileSync(launcher, "import {readFileSync} from 'node:fs';console.log(JSON.stringify({event:process.argv[2],input:readFileSync(0,'utf8')}));process.exit(17);\n");
    const hooks = JSON.parse(reconcileCodexHooks("{}", launcher));
    const command = hooks.hooks.SessionStart[0].hooks[0].command;
    const result = process.platform === "win32"
      ? spawnSync(process.env.ComSpec!, ["/d", "/s", "/c", command], { encoding: "utf8", input: "literal ü input\n", windowsVerbatimArguments: true })
      : spawnSync("/bin/sh", ["-c", command], { encoding: "utf8", input: "literal ü input\n" });
    expect(result.status, result.stderr).toBe(17);
    expect(JSON.parse(result.stdout)).toEqual({ event: "sessionstart", input: "literal ü input\n" });
  });

  it.each([
    ["LF and final newline", "\n", "\n", "\n"],
    ["CRLF and final newline", "\r\n", "\r\n", "\r\n"],
    ["mixed endings and no final newline", "\r\n", "\n", ""],
    ["mixed endings and CRLF EOF", "\n", "\r\n", "\r\n"],
  ])("preserves adjacent operator comments and user MCP bytes through repeated actual writes: %s", async (_label, managedEol, userEol, eof) => {
    const paths = await fixture();
    mkdirSync(paths.codexHome, { recursive: true });
    const prefix = `# operator prefix${managedEol}[features]${managedEol}hooks = true${managedEol}` +
      `[plugins."${pluginId}"]${managedEol}enabled = false${managedEol}`;
    const user = [
      "  # operator comment retained exactly",
      "[mcp_servers.xerj]",
      'command = "/operator/unrelated-server" # keep operator command',
      'args = ["--operator-option", "keep spaces"]',
      "enabled = false",
      "# trailing operator comment",
    ].join(userEol) + eof;
    const source = prefix + `[mcp_servers.context-mode]${managedEol}` +
      `command = "old"${managedEol}args = ["/old/context-mode-mcp.mjs"]${managedEol}${managedEol}` + user;
    const configPath = join(paths.codexHome, "config.toml");
    writeFileSync(configPath, source, { mode: 0o600 });
    const first = configureCodexIntegration({ ...paths, pluginId });
    const output = readFileSync(configPath, "utf8");
    expect(first.changed).toContain(configPath);
    expect(output.startsWith(prefix)).toBe(true);
    expect(output.endsWith(user)).toBe(true);
    expect(statSync(configPath).mode & 0o777).toBe(0o600);
    const parse = (text: string) => {
      const parsed = spawnSync("python3", ["-c", "import json,sys,tomllib; print(json.dumps(tomllib.loads(sys.stdin.read())['mcp_servers']['xerj']))"], { input: text, encoding: "utf8" });
      expect(parsed.status, parsed.stderr).toBe(0);
      return JSON.parse(parsed.stdout);
    };
    expect(parse(output)).toEqual(parse(source));
    expect(configureCodexIntegration({ ...paths, pluginId }).changed).toEqual([]);
    expect(readFileSync(configPath, "utf8")).toBe(output);
  });

  it.each(['"""', "'''"])("keeps table-like text and comment markers inside multiline values (%s)", quote => {
    const unrelated = `description = ${quote}\n[features]\nhooks = false\n[mcp_servers.context-mode]\n# text, not an operator comment\n${quote}\n` +
      '[mcp_servers.operator]\nargs = [\n  "[mcp_servers.context-mode]", # array note\n  "keep # literal",\n]\n';
    const source = unrelated + '\n[mcp_servers.context-mode]\ncommand = "old"\n' +
      '# preserved standalone note\nargs = [\n  "old", # preserved inline note\n]\n';
    const output = reconcileCodexToml(source, { launcherPath: "/new/mcp.mjs", pluginId });
    expect(output.startsWith(unrelated)).toBe(true);
    expect(output).toContain("# preserved standalone note\n");
    expect(output).toContain(" # preserved inline note\n");
    expect(output).toContain('args = ["/new/mcp.mjs"]');
    expect(reconcileCodexToml(output, { launcherPath: "/new/mcp.mjs", pluginId })).toBe(output);
  });

  it("removes a complete legacy inline assignment without touching its neighboring multiline value", () => {
    const user = 'operator = { command = "keep", args = ["[mcp_servers.context-mode]", "# literal"] }\r\n';
    const source = '[mcp_servers]\r\ncontext-mode = { command = "old", args = ["old"] } # operator note\r\n' + user;
    const output = reconcileCodexToml(source, { launcherPath: "/new/mcp.mjs", pluginId });
    expect(output).toContain(user);
    expect(output).toContain(" # operator note\r\n");
    expect(output).not.toContain('command = "old"');
    expect(reconcileCodexToml(output, { launcherPath: "/new/mcp.mjs", pluginId })).toBe(output);
  });

  it.each([
    'mcp_servers = { operator = { command = "/operator/server" } }\n',
    '"mcp_servers" = { operator = { command = "/operator/server" } }\n',
    "'mcp_servers' = { operator = { command = '/operator/server' } }\n",
    `[plugins]\n"${pluginId}" = { enabled = true }\n`,
    `["plugins"]\n'${pluginId}' = { enabled = true }\n`,
    `plugins."${pluginId}" = { enabled = true }\n`,
    `"plugins".'${pluginId}' = { enabled = true }\n`,
    'mcp_servers."context-mode".command = "old"\n',
    '[mcp_servers]\n"context-mode".args = ["old"]\n',
    `[plugins]\n"${pluginId}".enabled = true\n`,
    '[mcp_servers.context-mode.command]\noperator = true\n',
    '[features.hooks]\noperator = true\n',
    `[plugins."${pluginId}".enabled]\noperator = true\n`,
    '[[mcp_servers]]\noperator = "keep"\n',
    '[[plugins]]\noperator = "keep"\n',
  ])("rejects valid but unsupported managed-parent forms before any integration write: %s", async source => {
    const parsed = spawnSync("python3", ["-c", "import sys,tomllib; tomllib.loads(sys.stdin.read())"], { input: source, encoding: "utf8" });
    expect(parsed.status, parsed.stderr).toBe(0);
    const paths = await fixture();
    mkdirSync(join(paths.codexHome, "bin"), { recursive: true });
    const files = {
      "config.toml": source,
      "hooks.json": '{"operator":true}\n',
      "bin/context-mode-mcp.mjs": "// keep current MCP launcher\n",
      "bin/context-mode-hook.mjs": "// keep current hook launcher\n",
    };
    for (const [name, text] of Object.entries(files)) writeFileSync(join(paths.codexHome, name), text);
    expect(() => configureCodexIntegration({ ...paths, pluginId })).toThrow("Unsupported or ambiguous Codex TOML");
    for (const [name, text] of Object.entries(files)) expect(readFileSync(join(paths.codexHome, name), "utf8")).toBe(text);
  });

  it.each([
    '[mcp_servers]\noperator = { command = "/operator/server" }\n',
    '"mcp_servers".operator.command = "/operator/server"\n',
    'plugins.operator = { enabled = true }\n',
    '[mcp_servers.context-mode.env]\nOPERATOR = "keep"\n',
  ])("preserves supported sibling/child tables with valid output and repeat stability: %s", source => {
    const output = reconcileCodexToml(source, { launcherPath: "/new/mcp.mjs", pluginId });
    expect(output.startsWith(source)).toBe(true);
    const parsed = spawnSync("python3", ["-c", "import sys,tomllib; tomllib.loads(sys.stdin.read())"], { input: output, encoding: "utf8" });
    expect(parsed.status, parsed.stderr).toBe(0);
    expect(reconcileCodexToml(output, { launcherPath: "/new/mcp.mjs", pluginId })).toBe(output);
  });

  it.each([
    '[mcp_servers.context-mode]\ncommand = """unterminated',
    '[mcp_servers.context-mode]\nargs = ["old", }\n',
    '[features]\nhooks = false\nhooks = true\n',
    '[mcp_servers.context-mode]\ncommand = "old"\n[mcp_servers."context-mode"]\ncommand = "other"\n',
    'features.hooks = false\n',
    '[[mcp_servers.context-mode]]\ncommand = "old"\n',
    'description = "invalid\\\ncontinuation"\n',
  ])("rejects unsupported or ambiguous TOML before changing any integration file: %s", async source => {
    const paths = await fixture();
    mkdirSync(join(paths.codexHome, "bin"), { recursive: true });
    const files = {
      "config.toml": source,
      "hooks.json": '{"operator":true}\n',
      "bin/context-mode-mcp.mjs": "// keep current MCP launcher\n",
      "bin/context-mode-hook.mjs": "// keep current hook launcher\n",
    };
    for (const [name, text] of Object.entries(files)) writeFileSync(join(paths.codexHome, name), text);
    expect(() => configureCodexIntegration({ ...paths, pluginId })).toThrow("Unsupported or ambiguous Codex TOML");
    for (const [name, text] of Object.entries(files)) expect(readFileSync(join(paths.codexHome, name), "utf8")).toBe(text);
  });
  it("refuses a prerelease cache fixture before it can replace the live launcher", async () => {
    const paths = await fixture();
    const invalidRoot = join(paths.pluginRoot, "..", "0.0.0-test");
    mkdirSync(join(invalidRoot, "hooks"), { recursive: true });
    writeFileSync(join(invalidRoot, "package.json"), JSON.stringify({ version: "0.0.0-test" }));
    writeFileSync(join(invalidRoot, "start.mjs"), "// test\n");
    writeFileSync(join(invalidRoot, "hooks", "runtime-hook.mjs"), "// test\n");

    expect(() => configureCodexIntegration({ ...paths, pluginRoot: invalidRoot, pluginId })).toThrow(
      "context-mode plugin root must end with a stable package version",
    );
    expect(existsSync(join(paths.codexHome, "bin", "context-mode-mcp.mjs"))).toBe(false);
  });

  it("creates a fresh registration, hooks, and space-safe launchers", async () => {
    const paths = await fixture();
    const result = configureCodexIntegration({ ...paths, pluginId });

    const config = readFileSync(result.configPath, "utf8");
    expect(config).toContain("[features]\nhooks = true");
    expect(config).toContain("[mcp_servers.context-mode]");
    expect(config).toContain(`args = [${JSON.stringify(result.launcherPath)}]`);
    expect(config).toContain("required = true");
    const forwarded = JSON.parse(config.match(/^env_vars = (\[.*\])$/m)![1]);
    expect(forwarded).toEqual(["GESTALT_SESSION_TMP_CONTEXT", "TMPDIR", "TMP", "TEMP"]);
    expect(config).toContain(`[plugins.${JSON.stringify(pluginId)}]\nenabled = false`);
    expect(readFileSync(result.launcherPath, "utf8")).toContain(
      `process.env.CONTEXT_MODE_WORKSPACE ||= process.cwd()`,
    );
    expect(readFileSync(result.hookLauncherPath, "utf8")).toContain(paths.pluginRoot);
    expect(statSync(result.launcherPath).mode & 0o111).not.toBe(0);

    const hooks = JSON.parse(readFileSync(result.hooksPath, "utf8"));
    expect(Object.keys(hooks.hooks)).toEqual([
      "PreToolUse",
      "PostToolUse",
      "SessionStart",
      "SubagentStart",
      "PreCompact",
      "UserPromptSubmit",
      "Stop",
    ]);
    expect(hooks.hooks.SessionStart[0].hooks[0].command).toBe(
      `node --input-type=commonjs -e "/* context-mode hook codex sessionstart */ process.argv[1]=Buffer.from(process.argv[1],'base64').toString('utf8'); import(require('node:url').pathToFileURL(process.argv[1]).href)" ${Buffer.from(result.hookLauncherPath).toString("base64")} sessionstart`,
    );
  });

  it("upgrades a config with no MCP section while preserving unrelated TOML", () => {
    const output = reconcileCodexToml(
      'approval_policy = "never"\n\n[features]\nexperimental = true\n',
      { launcherPath: "/tmp/context mode/mcp.mjs", pluginId },
    );
    expect(output).toContain('approval_policy = "never"');
    expect(output).toContain("experimental = true");
    expect(output).toContain("hooks = true");
    expect(output.match(/\[mcp_servers\.context-mode]/g)).toHaveLength(1);
  });

  it("upgrades missing hook configuration and preserves unrelated hook entries", () => {
    const source = JSON.stringify({
      custom: { preserved: true },
      hooks: {
        SessionStart: [{ hooks: [{ type: "command", command: "node unrelated.mjs" }] }],
      },
    });
    const output = JSON.parse(reconcileCodexHooks(source, "/tmp/context mode/hook.mjs"));
    expect(output.custom).toEqual({ preserved: true });
    expect(output.hooks.SessionStart).toHaveLength(2);
    expect(output.hooks.SessionStart[0].hooks[0].command).toBe("node unrelated.mjs");
  });

  it("repairs partial and legacy registrations without duplicating managed entries", () => {
    const source = `
[features]
hooks = false

[mcp_servers]
context-mode = { command = "context-mode" }

[mcp_servers."context-mode"]
command = "old"

[plugins."${pluginId}".mcp_servers.context-mode]
enabled = true
`;
    const output = reconcileCodexToml(source, { launcherPath: "/new/mcp.mjs", pluginId });
    expect(output.match(/^hooks = true$/gm)).toHaveLength(1);
    expect(output.match(/\[mcp_servers\.context-mode]/g)).toHaveLength(1);
    expect(output).not.toContain('command = "old"');
    expect(output).not.toContain('context-mode = { command = "context-mode" }');
    expect(output.match(/mcp_servers\.context-mode]/g)).toHaveLength(1);
    expect(output).toContain(`[plugins."${pluginId}"]\nenabled = false`);
  });

  it("replaces legacy context-mode hooks but keeps hooks owned by others", () => {
    const source = JSON.stringify({
      hooks: {
        Stop: [
          { hooks: [{ type: "command", command: "context-mode hook codex stop" }] },
          { hooks: [{ type: "command", command: "node keep-this.mjs" }] },
        ],
      },
      preserved: 42,
    });
    const output = JSON.parse(reconcileCodexHooks(source, "/new/context-mode-hook.mjs"));
    expect(output.preserved).toBe(42);
    expect(output.hooks.Stop).toHaveLength(2);
    expect(output.hooks.Stop[0].hooks[0].command).toBe("node keep-this.mjs");
    expect(output.hooks.Stop[1].hooks[0].command).toContain(Buffer.from("/new/context-mode-hook.mjs").toString("base64"));
  });

  it("is byte-idempotent after upgrading a partially configured installation", async () => {
    const paths = await fixture();
    mkdirSync(paths.codexHome, { recursive: true });
    writeFileSync(join(paths.codexHome, "config.toml"), 'model = "gpt-5.5"\n');
    writeFileSync(join(paths.codexHome, "hooks.json"), '{"unrelated":true}\n');
    const first = configureCodexIntegration({ ...paths, pluginId });
    const snapshot = first.changed.map((path) => [path, readFileSync(path, "utf8")] as const);

    const second = configureCodexIntegration({ ...paths, pluginId });
    expect(second.changed).toEqual([]);
    for (const [path, contents] of snapshot) expect(readFileSync(path, "utf8")).toBe(contents);
  });
});
