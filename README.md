<h1 align="center">
  Gestalt Agents Orchestrator Methodology<br/><br/>
  <sub>We invite you to stop assembling the pieces and start perceiving the whole.</sub>
</h1>

<p align="center">
  <a href="https://dyne.org">
    <img src="https://img.shields.io/badge/%3C%2F%3E%20with%20%E2%9D%A4%20by-Dyne.org-blue.svg" alt="Dyne.org">
  </a>
</p>

<br><br>

This methodology is based on Emacs org-mode and concepts by Ludwig Wittgenstein

### 📖 More info on [dyne.org/gestalt](https://dyne.org/gestalt) <!-- omit in toc -->


## Org-mode plan and development

This method optimizes on token usage and quality of code by leveraging
org-mode as planning format and context-mode as token saving memory
system. It adopts a light multi-agent setup to keep the workflow and
avoid stall. The author records each L1 model and effort using the [policy handoff contract](plugins/gestalt/skills/org-plan/references/model-policy-workflow.md):

```text
root (depth 0, org-plan-reviewer, read-only)
└── executor (depth 1, L1 model/effort, only code writer)
```

The root also performs the director, supervisor, and routine reviewer duties.
It directly launches one fresh executor for each L1, supervises its evidence
gates, and reviews its uncommitted result. Rejected work returns to the same
executor; accepted work is committed once before that executor closes.
This keeps the root active with only one subagent below it. Evidence flows
upward as concise summaries; raw test and inspection logs stay outside
conversational context. The root gives brief user-facing updates such as
`L1 2/5 — Validate release metadata: in review`.

After all L1s are REVIEWED and their executors have closed, the root launches
one fresh default subagent with the terminal review model and thinking depth. That agent
fixes any P0/P1 findings as the sole writer before final acceptance.

Set role defaults in Mobile Configuration or edit `~/.gestalt/org-plan-models.json`
(under `GESTALT_HOME` when set). Run `codex debug models` to find model IDs and
their supported thinking depths.
For example:

```json
{"executor":{"model":"gpt-6.2-sol","reasoningEffort":"medium"},"terminalReview":{"model":"gpt-6.2-astra","reasoningEffort":"high"}}
```

`org-plan role-settings` shows defaults. With `PLAN L1_ID` or `PLAN --terminal`
it shows the plan's explicit pair, falling back to the corresponding default.

Supervision is completion-driven. An executor owns its entire L1 but returns a
concise evidence report whenever an L2 reaches DONE. In checkpoint-capable
Mobile sessions, the root validates and publishes that L2 as a compact final
answer; the next automatic turn resumes the same executor. Each answer lists
the new behavior, changed files, focused verification, pending L1 commit, and
next action. Accepted L1 answers roll up their L2s and name the resulting
commit. Without L2 checkpoint support, the root uses the legacy same-turn
continuation. Neither role yields merely for progress, time, or token usage. The root stops
only when every plan L1 is REVIEWED and final gates pass, or when a genuine
external blocker requires user input or changed external state.

Every new or resumed relay session signals supervision before it recovers
milestone or executor state, including when the plan is already WIP. Mobile
uses a fresh status directory for a resumed relay session; repeated signaling
inside one directory retains the existing document so a later root turn cannot
override explicit manual Off. Starting supervision has an observable
postcondition: the retained plan either
has healthy Mobile control evidence, or the root emits one bounded compatibility
warning and continues in the same turn. On an incomplete plan it must choose a
real disposition—work, same-executor follow-up, review/correction, an accepted
checkpoint followed immediately by its boundary final, an accepted one-shot
wait lease, structured attention, or explicit manual Off. A status message
alone never ends supervision. Executors
and their displayed roster entries use exact names such as `l2` (or canonical
`l2` for a replacement physical slot such as `l2_g2`); titles and generated
nicknames are never appended.

A wait lease is a valid yield disposition only after Mobile returns
`accepted:true`. If the tool is unavailable or returns `accepted:false`, the
root keeps supervising in the same turn so an idle executor cannot be stranded
without an automatic continuation.

Context-mode transports evidence; it does not spawn agents.

### Optional mobile attention protocol

Supervised roles may consume the mobile-managed, schema-v1
`gestalt_org_plan_attention` dynamic tool for a genuine external blocker. It is
optional: the Org Plan workflow remains fully usable without mobile or the
tool. The versioned reason vocabulary and fail-closed compatibility rule live
in the [attention protocol](plugins/gestalt/skills/org-plan/references/attention-protocol.md).

## 🎮 Quick setup

Gestalt includes three consolidated engineering skills by default:

- [`gestalt:coding`](plugins/gestalt/skills/coding/SKILL.md) handles code changes,
  features, domain modeling, and architecture with proportional complexity.
- [`gestalt:scripting`](plugins/gestalt/skills/scripting/SKILL.md) handles Bash,
  POSIX shell, command pipelines, and reliable automation.
- [`gestalt:security`](plugins/gestalt/skills/security/SKILL.md) handles requested
  security reviews, secure implementation, fixes, and sensitive-code ownership.

They support automatic selection from task wording and explicit invocation.
Each is self-contained; no separate source skill is needed. The optional extras
installer no longer selects their eight predecessors. Existing user-installed
copies are not removed automatically. See [source and adaptation records](plugins/gestalt/UPSTREAM.md)
for coverage, licensing, and preserved tooling.

### Requirements

Gestalt setup requires Node.js 24 or newer, npm, and a compatible Codex CLI.
The underlying context-mode runtime supports Node.js 22.5 or newer; native
setup uses Node 24+. It uses Bun for dependency installation when a working
Bun executable is available. Fresh runtime preparation needs network access
and the dependency's prebuilt binary for the current OS, architecture and Node
ABI. Setup does not compile native addons or install compilers.

`node gestalt-setup.mjs` owns installation on every platform. The existing
`gestalt-setup.sh` is a Unix adapter. Import-safe managed callers use the
[setup API v1](scripts/setup-api.md) with an explicit owned-command capability;
standalone Node execution makes no complete-tree ownership claim. Setup never changes global npm lifecycle
configuration: dependency installation disables lifecycle scripts, then runs
the two allowlisted dependency installer JS entrypoints directly through Node.
TypeScript and esbuild also run through Node APIs without command-shell shims.
A missing compatible prebuilt native binary fails explicitly. A verified runtime is reused offline;
`--force` rebuilds it. Setup locks both managed homes and restores managed
profile/runtime files on failure. Managed roots must be private to the current
user; existing broader permissions are refused without changing them. Unknown interrupted snapshots are retained
for inspection. Native installed helper and hook support is being validated
separately before a Windows support claim.

### Fresh Codex install

Gestalt uses an isolated Codex home at `~/.codex-gestalt`. Add the marketplace
to that profile and locate its checkout:

```sh
export CODEX_HOME="$HOME/.codex-gestalt" && mkdir -p "$CODEX_HOME"
codex plugin marketplace add dyne/gestalt-agents
"$CODEX_HOME/.tmp/marketplaces/dyne-gestalt-agents/gestalt-setup.sh"
```

You may change 'add' to 'upgrade' in the middle of the second line.

If you use `codex-profile` then add `alias gestalt='codex-profile cli gestalt'` else invoke `CODEX_HOME="$HOME/.codex-gestalt" codex`.


### Developer's installl

You may also run `gestalt-setup.sh` from a development checkout. If Codex has a
different marketplace snapshot configured, the script continues from that
snapshot automatically and preserves its arguments.

The script defaults `CODEX_HOME` to `~/.codex-gestalt`, installs both plugins,
and prepares context-mode under `~/.gestalt`. Setup generates `org-plan-reviewer` and `org-plan-executor`,
then removes the obsolete
`~/.codex-gestalt/agents/org-plan-supervisor.toml`. It also reconciles the
context-mode MCP and lifecycle-hook entries in `config.toml` and `hooks.json`.
The reconciler preserves unrelated settings and is byte-idempotent. It disables
the plugin-manifest contribution while retaining the installed package, because
current Codex does not pass its session workspace to plugin MCP children; the
native launcher supplies the Codex process workspace and avoids duplicate MCP
and hook registrations.
Current Codex already defaults the V1 agent depth to one and enables stable
lifecycle hooks. The former `features.plugin_hooks` flag has been removed, so
Gestalt only enables the stable `features.hooks` gate required by its generated
hook configuration. On an older installation, remove an
`agents.max_depth = 2` override.

Setup also verifies the app-server's real `skills/list` response contains every
enabled `$gestalt:<skill-name>` distributed by the installed release. Setup
fails rather than reporting success when the session catalog disagrees with
the plugin. Setup checks the Org Plan wrapper, Node modules and MIT notice
against bundles in `$CODEX_HOME/lib/gestalt-org-plan/bundles`. It reuses a
complete match after validating the file list, hashes, modes and helper.
A change stages a new bundle. One atomic replacement activates
the stable `$CODEX_HOME/bin/org-plan` command. Launchers should add
`$CODEX_HOME/bin` to `PATH`. Each invocation selects one complete bundle,
including imports made after an upgrade. Failed validation keeps the previous
helper available, and existing flat installations migrate without changing
their public command path.

Repeated setup with unchanged files needs no extra bundle. Running helpers
can still use older bundles and legacy flat modules. Remove those only during
offline maintenance after confirming that no helper or setup process uses the
installation. Setup cleans private interrupted stages only when their unique
owner record matches a process proven absent. If setup times out waiting for
the reported publication lock, inspect that exact lock and its ownership
record; retry after its owner exits. Missing or inaccessible ownership fails
closed and needs manual inspection. Age alone does not establish an abandoned
lock. These guarantees concern atomic visibility, not power-loss durability.

The bundled `gestalt-org-plan` MCP server explicitly approves its local plan
and lifecycle tools, matching the trusted context-mode server. Codex's
`approval_policy = "never"` forbids approval prompts; it does not approve a
write-capable MCP tool automatically. Without the server's approval setting,
read-only plan queries work while startup signals and lifecycle updates fail.
Explicit user per-tool approval overrides still take precedence.
The server also forwards Mobile's session-specific status directory (or its
legacy status file), so typed lifecycle calls publish to the same relay
session as CLI helper calls.

Setup now checks the effective MCP permission configuration before reporting
success. Launchers can repeat the read-only check outside the agent sandbox
with the intended session policy; see the bundled Org-plan skill's
[startup diagnostics](plugins/gestalt/skills/org-plan/references/startup-diagnostics.md).
The diagnostic starts no turn and changes no permission or plan state.
Automated approval tests use a local Responses fixture to exercise Codex's
model-triggered MCP gate without credentials or paid model calls, including
explicit per-tool overrides and status publication.
Typed `supervision-start` signals also retain the existing same-session startup
marker, matching the CLI and preserving a deliberate Autopilot Off.

Pass `--extra-skills` to opt into the marketplace's curated third-party skill
set. This uses `npx skills` in project scope and keeps its canonical skill
payloads and lock metadata under `${GESTALT_HOME:-$HOME/.gestalt}`, then links
each non-conflicting entry into `CODEX_HOME/skills`. The option requires network
access and is intentionally disabled during normal setup. Use
`--extra-skills-only` to install or refresh only that curated set without
repeating runtime preparation or plugin installation.

Start or restart Codex with that home, verify the effective installation, and
run `ctx-doctor` in a new session:

```sh
export CODEX_HOME="$HOME/.codex-gestalt"
export PATH="$HOME/.gestalt/bin:$CODEX_HOME/bin:$PATH"
codex plugin list --marketplace dyne-gestalt-agents --json
codex
```

### Runtime preparation details

Run `./gestalt-setup.sh` again after a marketplace upgrade. Use
`./gestalt-setup.sh --prepare-only` to install the external runtime without
installing plugins or changing the isolated Codex home, and `--force` to replace
an invalid prepared runtime. A single runtime lives under
`${GESTALT_HOME:-$HOME/.gestalt}/runtime/context-mode/`. Its manifest checks the
package version, operating system, CPU architecture, and Node ABI. Setup builds
and verifies a temporary replacement before switching, then removes the previous
copy, including the old version-directory layout. A failed build keeps the
previous runtime. Restart sessions after updating.

Setup also installs `context-mode` and `org-plan` in
`${GESTALT_HOME:-$HOME/.gestalt}/bin/`. Add that directory to your shell's `PATH`,
or invoke the commands by their full paths. These are small managed launchers;
the Org-plan launcher preserves the helper's relative module lookup. Future
commands can use the same explicit registry in `scripts/install-managed-commands.mjs`.
User-owned files in that directory are never overwritten.

Set `CODEX_HOME`
explicitly only to test or install an additional isolated Gestalt profile.
Use `./gestalt-setup.sh --force` to rebuild and replace that runtime.

Marketplace installation does not execute setup automatically. On an existing
installation, upgrade the marketplace and rerun its setup script:

```sh
export CODEX_HOME="$HOME/.codex-gestalt"
codex plugin marketplace upgrade dyne-gestalt-agents
"$CODEX_HOME/.tmp/marketplaces/dyne-gestalt-agents/gestalt-setup.sh"
```

Do not add duplicate MCP or hook configuration; rerun setup to repair old or
partial registrations. If startup still fails after forced preparation,
confirm that another context-mode marketplace variant is not also enabled.
`CONTEXT_MODE_NOT_PREPARED` identifies a missing, incompatible,
or damaged external runtime; rerun setup with `--force` and restart Codex. MCP
and hook startup are side-effect free: only setup installs, builds, or repairs
the external runtime.

## 🧪 Testing (only for developers of this repo)

Run the same complete validation used by CI before publishing changes:

```
bash tests/ci.sh
```

The validation covers repository and Gestalt contracts, plugin and skill
ingestion, context-mode integrity and Codex-focused tests, skill discovery,
nested MCP startup, shell linting, release versioning, and release-workflow
contracts. It also installs both plugins through the current Codex CLI in an
isolated home. GitHub runs it on Linux and macOS with Node.js 22.12.0. The
release job starts only after both operating-system jobs pass.

Releases use conventional commits with `ietf-tools/semver-action@v1`. The
stable release line starts at `v2.0.0`; historical `v0.x` tags are excluded
from future version calculations. Each release assigns the same version to the
Gestalt plugin and Gestalt’s context-mode fork. `feat` advances the
minor version, supported fix-oriented commit types advance the patch version,
and breaking changes advance the major version.

Each GitHub release includes `gestalt-agents-vX.Y.Z.zip`. The bundle
contains the repository marketplace metadata, the Gestalt plugin and its full
skill set, the context-mode plugin and runtime sources, `gestalt-setup.sh`, and
the user documentation. This keeps the complete installation together while
retaining per-skill activation and Org Plan's explicit milestone skill loading.
`SHA256SUMS` covers both release archives.

For **Codex desktop classic plan drafting**, download `org-plan-vX.Y.Z.zip`
from [Releases](https://github.com/dyne/gestalt-agents/releases). This is a
single-skill plugin ZIP for ChatGPT's drag-and-drop or Upload plugin importer.
Its root contains `.codex-plugin/plugin.json` and `LICENSE`; its only skill is
`skills/org-plan/`, containing `SKILL.md`, skill interface metadata, and the plan
template. The plugin manifest includes the release version, Dyne.org foundation
attribution and copyright, and `https://dyne.org/gestalt`. See the
[OpenAI plugin layout](https://developers.openai.com/plugins/build/plugins).
For filesystem installation, extract to a temporary directory and copy only
`skills/org-plan/` into `~/.agents/skills/`, then restart the session. Then ask:
`Use $org-plan to draft a detailed implementation plan for <your task>.`

This authoring-only edition needs no Gestalt installation or MCP server. It
teaches detailed L1/L2 structure, repository investigation, dependencies,
task-skill selection, tests, and acceptance criteria. It writes local plans under
the workspace's `.gestalt/` directory and stops at handoff. Missing task skills
remain explicit draft prerequisites. It does not execute plans or supply the
Gestalt supervision runtime. Avoid enabling it alongside the full Gestalt
`org-plan` skill, which has the same name and includes execution instructions.
The maintained desktop templates live beside the canonical skill under
`plugins/gestalt/skills/org-plan/assets/desktop/`; release packaging renames
`SKILL.md.in` to `SKILL.md` and versions `plugin.json.in` from the release tag,
without adding another discoverable source skill.

# 📃 Plan

Each L1 starts unreviewed. After implementation and test gates make it
DONE, the root audits only requested DONE + UNREVIEWED
milestones. Accepted L1s remain reviewed as the plan grows, so later
refinements review only new or materially changed L1s. Final
acceptance still requires a current full-suite pass and clean intended
scope.

Each L1 also declares a non-empty `:SKILLS:` property containing exact
`$skill` references selected from the planner's complete
available skill catalog, including relevant `$gestalt:*` skills. A fresh executor
loads the declared task-specific list before inspecting or implementing the L1
and stops without edits when a required skill is unavailable. Executors may
load additional relevant skills as challenges arise without revising the plan.
Skills are loaded on demand, not all at startup; being advertised in the catalog
is not the same as having read their instructions. Conditional capabilities such
as `gestalt:serena` and `gestalt:playwright` still require verified runtime tools.
Skill use does not expand the plan's scope or the executor's authority.

## 💼 License

Copyright (C) 2025-2026 Dyne.org foundation

Designed and written by Denis "[Jaromil](https://jaromil.dyne.org/)" Roio.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as
published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public
License along with this program. If not, see
https://www.gnu.org/licenses/.

## Conditional managed tools

The conditional `gestalt:playwright` skill guides browser navigation, forms,
snapshots and screenshots only with profile opt-in and verified connected
managed tools. Install/update the MCP package explicitly through the manager;
Chrome remains externally maintained. Installation and skill discovery do not
enable browser access. Headless Chrome uses persistent workspace state, never
the personal browser profile. Host permissions and MCP tool approvals govern
filesystem access; shell sandbox roots do not confine the host MCP.

The single canonical skill is
[`plugins/gestalt/skills/playwright/SKILL.md`](plugins/gestalt/skills/playwright/SKILL.md),
which CLI/Mobile load for connected sessions. It needs no standalone Playwright
skills. Curated extras no longer install `playwright`, `playwright-cli`,
`playwright-interactive`, or the form/exploration/test-generation variants.
Previously installed copies are left untouched; deselect those alternatives in
profiles using managed Playwright to avoid competing browser instructions.

The optional L1 field `- Managed MCP :: playwright` declares a requirement;
it does not grant consent or install anything. Agents validates and exposes the
field, while CLI/Mobile must provide compatible host start/status/stop controls.
Use only controls actually exposed by the runtime; unavailable controls remain
unavailable. An acknowledged request may remain pending until a supported turn
boundary; only verified connected tools establish readiness. Read the
[browser lifecycle guide](plugins/gestalt/skills/playwright/references/lifecycle.md)
for supervisor requests, disabled profiles, missing Chrome and busy workspaces.

The conditional `gestalt:serena` skill uses the verified managed connection for
symbol navigation, references, diagnostics and structured edits in the active
workspace. CLI and Mobile select it only when its MCP connection is verified,
hooks are enabled and the session profile permits it. The connection always
uses `--context codex --mode editing`; native filesystem policy, per-tool
approvals and collaboration plan-mode instructions still govern edits. A
connected catalog does not prove language readiness: require a successful
symbol overview and fall back to native tools for unsupported languages or
startup failures. Use scoped native search for broad cross-project references
and context-mode to analyze large outputs. Startup
does not install or index Serena implicitly.

For adoption, use the [coordinated tools guide](plugins/gestalt/skills/context-mode/references/coordinated-tools.md):
it covers intent routing, repository readiness, safe diagnostics, evidence reuse,
older missing-field consumers and the limits of measured fixture costs.
