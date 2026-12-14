#!/usr/bin/env bash
set -Eeuo pipefail

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
codex_home=$(mktemp -d "$root/.codex-marketplace-smoke.XXXXXX")
gestalt_home=$(mktemp -d "$root/.gestalt-runtime-smoke.XXXXXX")
workspace=$(mktemp -d "$root/.context-mode-workspace-smoke.XXXXXX")
trap 'rm -rf "$codex_home" "$gestalt_home" "$workspace"' EXIT HUP INT TERM

CODEX_HOME="$codex_home" codex plugin marketplace add "$root" >/dev/null
mkdir -p "$codex_home/agents"
printf '%s\n' \
  'name = "org-plan-supervisor"' \
  'description = "Retired supervisor fixture"' \
  'developer_instructions = "legacy supervisor"' \
  >"$codex_home/agents/org-plan-supervisor.toml"
printf 'approval_policy = "never"\n' >"$codex_home/config.toml"
CODEX_HOME="$codex_home" GESTALT_HOME="$gestalt_home" CONTEXT_MODE_PACKAGE_MANAGER=npm \
  bash "$root/gestalt-setup.sh" >/dev/null
CODEX_HOME="$codex_home" codex plugin list \
  --marketplace dyne-gestalt-agents --json >"$codex_home/plugins.json"

python3 - "$codex_home/plugins.json" "$codex_home" "$gestalt_home" "$root" "$workspace" <<'PY'
import base64
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

payload = json.loads(Path(sys.argv[1]).read_text())
installed = {item["name"]: item for item in payload["installed"]}
assert set(installed) == {"gestalt", "context-mode"}, installed
assert all(item["installed"] for item in installed.values())
assert installed["gestalt"]["enabled"]
assert not installed["context-mode"]["enabled"]
assert all(item["marketplaceName"] == "dyne-gestalt-agents" for item in installed.values())

codex_home = Path(sys.argv[2])
gestalt_home = Path(sys.argv[3])
gestalt = codex_home / "plugins/cache/dyne-gestalt-agents/gestalt" / installed["gestalt"]["version"]
context_mode = codex_home / "plugins/cache/dyne-gestalt-agents/context-mode" / installed["context-mode"]["version"]
source_skills = {path.parent.name for path in (Path(sys.argv[4]) / "plugins/gestalt/skills").glob("*/SKILL.md")}
installed_skills = {path.parent.name for path in (gestalt / "skills").glob("*/SKILL.md")}
assert len(source_skills) == 19 and "xerj" not in source_skills
assert installed_skills == source_skills, (installed_skills, source_skills)
assert (gestalt / "skills/org-plan/SKILL.md").is_file()
assert (gestalt / ".mcp.json").is_file()
assert (gestalt / "org-plan-mcp.mjs").is_file()
assert (context_mode / "hooks/hooks.json").is_file()
assert (context_mode / ".mcp.json").is_file()
runtime = gestalt_home / "runtime/context-mode"
assert (runtime / ".context-mode-prepared.json").is_file()
assert (runtime / "scripts/runtime-lock.mjs").is_file()
assert (runtime / "node_modules/better-sqlite3/build/Release/better_sqlite3.node").is_file()
# Simulate Codex rematerializing its cache after setup.
import shutil
for relative in ("node_modules", ".context-mode-prepared.json", "server.bundle.mjs"):
    path = context_mode / relative
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()
assert (codex_home / "agents/org-plan-reviewer.toml").is_file()
assert (codex_home / "agents/org-plan-executor.toml").is_file()
assert not (codex_home / "agents/org-plan-supervisor.toml").exists()
assert (codex_home / "bin/org-plan").is_file()
config = (codex_home / "config.toml").read_text()
assert 'approval_policy = "never"' in config
assert "[features]\nhooks = true" in config
assert "[mcp_servers.context-mode]" in config
assert "required = true" in config
assert '[plugins."context-mode@dyne-gestalt-agents"]\nenabled = false' in config
assert (codex_home / "bin/context-mode-mcp.mjs").is_file()
assert (codex_home / "bin/context-mode-hook.mjs").is_file()
hooks = json.loads((codex_home / "hooks.json").read_text())
assert set(hooks["hooks"]) == {
    "PreToolUse", "PostToolUse", "SessionStart", "SubagentStart", "PreCompact", "UserPromptSubmit", "Stop"
}
events = {
    "PreToolUse": "pretooluse", "PostToolUse": "posttooluse",
    "SessionStart": "sessionstart", "PreCompact": "precompact",
    "UserPromptSubmit": "userpromptsubmit", "Stop": "stop",
}
for event, argument in events.items():
    commands = [hook["command"] for entry in hooks["hooks"][event] for hook in entry["hooks"]
                if f"context-mode hook codex {argument}" in hook["command"]]
    assert len(commands) == 1, (event, commands)
    args = shlex.split(commands[0])
    assert args[:3] == ["node", "--input-type=commonjs", "-e"] and len(args) == 6, args
    assert args[-1] == argument, args
    launcher = Path(base64.b64decode(args[-2], validate=True).decode("utf-8"))
    assert launcher == codex_home / "bin/context-mode-hook.mjs" and launcher.is_file(), launcher

# Execute the configured command after cache rematerialization; path encoding
# must preserve the real launcher, stdin event payload and external runtime.
workspace = Path(sys.argv[5])
session = next(hook["command"] for entry in hooks["hooks"]["SessionStart"] for hook in entry["hooks"]
               if "context-mode hook codex sessionstart" in hook["command"])
hook = subprocess.run(["/bin/sh", "-c", session],
    input=json.dumps({"source": "startup", "session_id": "codex-installed-hook", "cwd": str(workspace)}) + "\n",
    env={**os.environ, "CODEX_HOME": str(codex_home), "GESTALT_HOME": str(gestalt_home),
         "CONTEXT_MODE_WORKSPACE": str(workspace), "CONTEXT_MODE_DIR": str(gestalt_home / "smoke-hook-data")},
    cwd=workspace, text=True, capture_output=True, timeout=20)
assert hook.returncode == 0, hook.stderr
assert json.loads(hook.stdout)["hookSpecificOutput"]["hookEventName"] == "SessionStart", hook.stdout
PY

child_routing=$(CODEX_HOME="$codex_home" GESTALT_HOME="$gestalt_home" \
  node "$codex_home/bin/context-mode-hook.mjs" subagentstart </dev/null)
case "$child_routing" in
  *'curl -fsSL -o'*'ctx_fetch_and_index'*) ;;
  *) printf 'Installed SubagentStart hook did not emit download guidance\n' >&2; exit 1 ;;
esac
cli_child_routing=$(node "$gestalt_home/runtime/context-mode/cli.bundle.mjs" hook codex subagentstart </dev/null)
test "$cli_child_routing" = "$child_routing"

CODEX_HOME="$codex_home" node "$root/scripts/verify-gestalt-skill-catalog.mjs" "$root" \
  >"$codex_home/skills-catalog.out"
if ! grep -F 'verified 17 enabled fixed Gestalt skills and 2 conditional skills in skills/list' "$codex_home/skills-catalog.out" >/dev/null; then
  printf 'Unexpected installed Gestalt skill catalog:\n' >&2
  cat "$codex_home/skills-catalog.out" >&2
  exit 1
fi

context_version=$(node -p "JSON.parse(require('node:fs').readFileSync(process.argv[1], 'utf8')).installed.find(x => x.name === 'context-mode').version" "$codex_home/plugins.json")
context_cache="$codex_home/plugins/cache/dyne-gestalt-agents/context-mode/$context_version"
gestalt_version=$(node -p "JSON.parse(require('node:fs').readFileSync(process.argv[1], 'utf8')).installed.find(x => x.name === 'gestalt').version" "$codex_home/plugins.json")
gestalt_cache="$codex_home/plugins/cache/dyne-gestalt-agents/gestalt/$gestalt_version"
printf '%s\n%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | \
  timeout 20s node "$gestalt_cache/org-plan-mcp.mjs" >"$codex_home/org-plan-mcp.out"
python3 - "$codex_home/org-plan-mcp.out" <<'PY'
import json
import sys

messages = [json.loads(line) for line in open(sys.argv[1]) if line.startswith("{")]
tools = next(item["result"]["tools"] for item in messages if item.get("id") == 2)
assert {tool["name"] for tool in tools} >= {"org_plan_validate", "org_plan_l1_transition", "org_plan_signal"}
assert next(tool for tool in tools if tool["name"] == "org_plan_validate")["annotations"]["readOnlyHint"]
assert not next(tool for tool in tools if tool["name"] == "org_plan_l1_transition")["annotations"]["readOnlyHint"]
PY
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"codex-install-smoke","version":"1"}}}' |
  timeout 20s env CODEX_HOME="$codex_home" GESTALT_HOME="$gestalt_home" CONTEXT_MODE_WORKSPACE="$workspace" \
    node "$context_cache/start.mjs" >"$codex_home/mcp.out"
python3 - "$codex_home/mcp.out" <<'PY'
import json
import sys

messages = [json.loads(line) for line in open(sys.argv[1]) if line.startswith("{")]
assert any(
    item.get("id") == 1
    and item.get("result", {}).get("serverInfo", {}).get("name") == "context-mode"
    for item in messages
), messages
PY

CODEX_HOME="$codex_home" GESTALT_HOME="$gestalt_home" \
  node "$root/tests/helpers/assert-codex-mcp-tools.mjs" "$workspace" \
    ctx_execute ctx_execute_file ctx_batch_execute ctx_index ctx_search

before=$(sha256sum \
  "$codex_home/config.toml" \
  "$codex_home/hooks.json" \
  "$codex_home/bin/context-mode-mcp.mjs" \
  "$codex_home/bin/context-mode-hook.mjs")
CODEX_HOME="$codex_home" GESTALT_HOME="$gestalt_home" CONTEXT_MODE_PACKAGE_MANAGER=npm \
  bash "$root/gestalt-setup.sh" >/dev/null
after=$(sha256sum \
  "$codex_home/config.toml" \
  "$codex_home/hooks.json" \
  "$codex_home/bin/context-mode-mcp.mjs" \
  "$codex_home/bin/context-mode-hook.mjs")
test "$before" = "$after"

cat >>"$codex_home/config.toml" <<'TOML'

[plugins."gestalt@dyne-gestalt-agents".mcp_servers.gestalt-org-plan.tools.org_plan_signal]
approval_mode = "prompt"
TOML
conflict_before=$(sha256sum "$codex_home/config.toml")
if CODEX_HOME="$codex_home" node "$root/scripts/verify-gestalt-skill-catalog.mjs" "$root" \
  >"$codex_home/preflight-conflict.out" 2>&1; then
  printf 'startup verification must reject prompt-only Org-plan tools under never\n' >&2
  exit 1
fi
grep -F 'ORG_PLAN_APPROVAL_CONFLICT (org_plan_signal)' "$codex_home/preflight-conflict.out" >/dev/null
conflict_after=$(sha256sum "$codex_home/config.toml")
test "$conflict_before" = "$conflict_after"

printf 'Codex marketplace installation smoke test passed\n'
