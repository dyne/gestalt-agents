# Usage and architecture

This repository is a Codex marketplace containing the `gestalt` workflow plugin
and the `context-mode` runtime plugin.

## Codex setup

Setup requires Node.js 24 or newer, npm, a compatible Codex CLI and network
access for the first installation. Runtime preparation uses the dependency's
prebuilt native binary for the current OS, architecture and Node ABI; it does
not install compilers or compile native addons. A working Bun installation is
used for dependencies when available. Set `CONTEXT_MODE_PACKAGE_MANAGER=npm`
or `bun` to override automatic selection. Dependency installation disables
lifecycle scripts, then runs only the allowlisted installer JS entrypoints;
global npm lifecycle configuration is preserved.

`node gestalt-setup.mjs` works in PowerShell, cmd and Unix shells. The existing
`gestalt-setup.sh` is a Unix compatibility adapter. Windows users need no Bash,
Git Bash, WSL, Developer Mode or administrator rights. Programmatic callers can
use the import-safe [setup API v1](scripts/setup-api.md), including an explicit
owned-command capability for managed setup.

```sh
export CODEX_HOME="$HOME/.codex-gestalt"
codex plugin marketplace add dyne/gestalt-agents
codex plugin marketplace list
cd <MARKETPLACE_ROOT>
./gestalt-setup.sh
```

When setup is launched from another checkout, it automatically continues from
the marketplace snapshot configured in `~/.codex-gestalt`.

Marketplace installation does not run the setup script automatically. The
script installs both plugins, prepares a stable context-mode runtime under
`${GESTALT_HOME:-$HOME/.gestalt}`, verifies its artifact manifest, generates the
reviewer and executor profiles, and removes the retired supervisor profile. It
reconciles a native context-mode MCP entry, enables stable hooks, and installs
user-level hook launchers. Existing unrelated TOML and hook entries are
preserved, and repeating setup makes no further changes. Run setup again after
a marketplace upgrade; this also repairs older installations that have the
runtime but lack one or more registrations.

Useful modes:

```sh
./gestalt-setup.sh --prepare-only  # install only the external runtime
./gestalt-setup.sh --force         # reinstall dependencies and rebuild
./gestalt-setup.sh --dry-run       # print mutations without running them
./gestalt-setup.sh --extra-skills  # opt into curated third-party Codex skills
./gestalt-setup.sh --extra-skills-only  # update only the curated skill set
```

The curated list is maintained directly in the marketplace's
`scripts/setup-agents.mjs`. It runs `npx skills` in project scope so canonical copies
and lock metadata remain under `${GESTALT_HOME:-$HOME/.gestalt}` rather than
the normal global skills directory. Setup exposes them through per-skill links
(or native copies on Windows)
in `CODEX_HOME/skills` and preserves entries that already exist there.
`--extra-skills` cannot be combined with `--prepare-only`.
`--extra-skills-only` skips runtime preparation, marketplace registration,
plugin installation, and profile generation.

### Individual skill installs

The Gestalt plugin includes every linked companion. When selecting individual
skills with `npx skills`, include the companions for the references you need.
The installer copies selected skill directories and leaves out other siblings.

| Selected skill | Direct links to sibling skills |
| --- | --- |
| `verification-before-completion` | `development-testing` |
| `systematic-debugging` | `self-debug`, `development-testing` |
| `ctx-search` | `context-mode` |
| `context-mode` | `self-debug`, `org-plan` |
| `org-plan` | `serena`, `context-mode` |
| `self-debug` | `context-mode` |

For all references from `ctx-search`, include `context-mode`, `self-debug`,
`org-plan` and `serena`. Copying instructions alone does not configure runtime
services. Check tool availability before using them.

GitHub operations and commits load the shared
[`context-mode` account routing contract](plugins/gestalt/skills/context-mode/references/account-routing.md).
Include `context-mode` when installing `self-debug` individually. Missing required
routing guidance stops affected operations. A connected app or CLI login alone
does not prove compatibility with a managed workspace; use independently
authorized scoped host operations or stop. Unknown GitHub authority stops remote
operations; authorized local host commits retain their separate identity and
signing checks, including offline. Installation remains explicit and does not
configure accounts, grant permissions or replace mandatory host enforcement.

### GitHub pull requests

For example, ask Gestalt to “Create a PR from these changes using the GitHub
app on branch fix/menu.” When the app is authorized and local signing or
identity rules permit it, Gestalt uses the staged files to create one commit
on GitHub, then fetches that commit into the checkout. This requires no local
push credential. Private repositories still need read access for the fetch.
The current Codex GitHub app cannot supply your GPG signature. A commit
attributed to your GitHub account may be unsigned. When your own signature
is required, use the configured host signer and publish the exact commit
over Git. Adding a signature later changes the commit ID.

A local-only commit request keeps your changes on the host. Existing commits
retain their original IDs with native Git transport. When transport is
unavailable, Gestalt can ask to recreate specific commits through the app.
Approval is limited to the named commits, repository and destination branch.
Replacement commits get new IDs and cannot carry the original signatures.
The original local history stays intact.
See the [app commit workflow](plugins/gestalt/skills/context-mode/references/github-app-commit.md).

### Runtime settings

Current Codex defaults V1 agent depth to one. The former
`features.plugin_hooks` flag has been removed; setup enables the stable
`features.hooks` gate used by the generated `hooks.json`. An older explicit
`agents.max_depth = 2` override should be removed or changed to `1`.

Start Codex with `CODEX_HOME="$HOME/.codex-gestalt"` after setup or
configuration changes. Setup retains the context-mode plugin package as the
implementation source but disables its manifest contribution, then registers
one native MCP launcher and one user-level hook set. This compatibility bridge
is necessary because current Codex does not supply a session workspace to
plugin MCP children. Do not add duplicate MCP or hook configuration.

Verify the installation with:

```sh
codex plugin list --marketplace dyne-gestalt-agents --json
```

Then start a fresh Codex session and run `ctx-doctor`. If context-mode reports
`CONTEXT_MODE_NOT_PREPARED`, rerun `gestalt-setup.sh` and check the listed
runtime or build prerequisite.

## Distributed skills

The `gestalt` plugin distributes 19 Codex skills: nine development and engineering
skills, eight context-mode routing and command skills, and two conditional
managed capabilities (Serena and Playwright). The 17 non-conditional skills are
enabled by default; managed capabilities depend on runtime readiness.

Use `$gestalt:coding` for coding and architecture, `$gestalt:scripting` for Bash
and shell work, and `$gestalt:security` for requested security reviews, secure
implementation, hardening, or security ownership analysis. These three skills
allow implicit invocation, so matching ordinary task requests can select them
without an explicit skill name. Each contains its own detailed references and
needs none of the eight source skills it replaces. Security discovery is enabled
by default but does not turn ordinary coding into an unsolicited security audit.

Setup no longer selects the eight merged source skills in `--extra-skills`.
Existing separately installed copies are preserved; users who enable both may
see duplicate triggers and can choose to disable/remove their old copies.

Each skill has one canonical package under
`plugins/gestalt/skills/<skill-name>/`. Cross-references use exact
`$gestalt:<skill-name>` names. Use Codex's available native filesystem tools
for small reads, edits, mutations, and short command interaction; use
context-mode `ctx_*` operations for large or uncertain analysis, filtering,
indexing, and retrieval. Context-mode does not grant permission to mutate
files, install software, use the network, push changes, or perform another
external side effect.

## Org Plan execution

Supervised Org Plan execution uses two roles:

```text
director (depth 0, org-plan-reviewer, Sol or Terra, read-only)
└── executor (depth 1, org-plan-executor, Terra, only code writer)
```

The root director also performs the supervisor and reviewer duties. It remains
active, communicates with the user, launches one fresh executor for each L1,
checks evidence, and returns ACCEPT or REJECT directly to that executor. There
is no intermediate supervisor and no separate routine L1 reviewer subagent.
After every L1 is REVIEWED, one fresh subagent inheriting the root model and
reasoning effort performs the
required terminal whole-branch review and fixes any P0/P1 findings as the sole
writer.

The executor owns all implementation and corrective edits for its assigned L1.
Rejected work stays uncommitted and returns to the same executor. After ACCEPT,
the executor creates one conventional commit, marks the L1 REVIEWED, and exits.
The director then starts a fresh executor for the next L1.

Prepare the recommended profiles with:

```sh
plugins/gestalt/skills/org-plan/scripts/org-plan prepare-supervision
```

This creates `org-plan-reviewer` for a newly launched read-only root and
`org-plan-executor` for depth-one implementation. An already-running root keeps
the model selected by its Codex session while adopting the same director
contract.

Potentially large or uncertain inspections and test output stay in
context-mode or another context-preserving analysis path; short bounded
filesystem work stays native. Executors report only commands, status, pass/fail
counts, affected scope, and the smallest useful diagnostic excerpt.

## Context-mode runtime

Normal Codex startup never installs dependencies, compiles code, repairs a
registry, or writes generated files. Startup follows this path:

```text
Codex MCP start
  -> start.mjs in the replaceable Codex plugin cache
  -> resolve the shared managed runtime
  -> runtime-preflight.mjs (read only)
  -> ~/.gestalt/runtime/context-mode/server.bundle.mjs
```

Updates replace this one runtime after successful preparation; old version
directories are removed during migration. Stable commands are available at
`~/.gestalt/bin/context-mode` and `~/.gestalt/bin/org-plan` (or under `GESTALT_HOME`).
Restart sessions after updating the runtime.

`runtime-preflight.mjs` verifies the package version, platform, Node ABI, and SHA-256 artifact
manifest, including the native `better-sqlite3` binding. An incomplete external
runtime exits with code 78,
`CONTEXT_MODE_NOT_PREPARED`, the invalid paths, and the setup command.

Preparation is explicit:

```text
gestalt-setup.sh
  -> install-runtime.mjs
     -> copy source into a versioned external staging directory
     -> locked dependency install
     -> TypeScript check and bundle build
     -> bundle assertions
     -> versioned SHA-256 manifest
     -> atomic publication under ~/.gestalt
  -> codex plugin add
```

Runtime directories use the package version and
`<platform>-<architecture>-node-<modules ABI>` as their identity. They survive
Codex plugin-cache replacement and can be shared by profiles running the same
Node ABI. `GESTALT_HOME` must be absolute when set. The setup lock prevents
concurrent installers from publishing a partial runtime; MCP and hook startup
are read-only and do not acquire it. Codex hooks use a cache-local launcher that
loads their implementations from the same external runtime.

`package.json` is a private dependency and build manifest. Codex marketplace
installation does not use npm publication metadata or npm lifecycle scripts.
The repository-level setup script is the required pre-flight because Codex has
no marketplace install-build hook, generated bundles are not committed, and
Codex may rematerialize its plugin cache when a session starts.

The context-mode plugin contains the Codex MCP and hook implementations. Setup
installs stable launchers under `CODEX_HOME/bin`, registers the native MCP in
`config.toml`, and merges the lifecycle entries into `CODEX_HOME/hooks.json`.
The cache-local manifest remains a packaging fallback, but setup disables that
contribution to prevent duplicate servers and hooks.

## Maintainer verification

Run the same complete validation used by CI before publishing:

```sh
bash tests/ci.sh
git diff --check
```

Startup coverage verifies that:

1. the launcher and preflight contain no install, build, child-process, or
   write path;
2. an incomplete runtime fails quickly with the stable diagnostic;
3. explicit preparation is concurrency-safe and produces a valid MCP
   `initialize` and `tools/list` exchange after the plugin cache is recreated;
4. Codex hooks do not invoke preparation;
5. plugin manifests, runtime artifacts, skill metadata, and skill discovery
   remain consistent.

The full suite also validates plugin layout, marketplace metadata, Org Plan
state transitions and generated profiles, ShellCheck results, context-mode
integrity, its Codex-focused Vitest suite, and nested MCP startup. GitHub runs
the canonical command on Linux and macOS with Node.js 22.12.0 and verifies both
plugins through the current Codex CLI's real marketplace installation path. A
push to `main` can enter the release job only after both validation jobs pass.

### Maintain the context-mode fork

Edit `plugins/context-mode/` directly. Gestalt maintains and releases this fork
as part of Gestalt Agents. [Origin and attribution](plugins/context-mode/UPSTREAM.md)
record the original import.

Stage intentional changes and run
`bash tests/plugins/context-mode/test-source-integrity.sh`. This offline
check compares the working files and executable modes against a ZIP of the
Git index. Release packaging builds the inventory in memory and checks every
context-mode file in the actual release ZIP against the source.

The release workflow fingerprints the fork before and after a version bump.
It compares the two source digests, ignoring only the top-level `version` in
the context-mode plugin manifest and runtime package. Any change to other
manifest values, source files or executable bits fails the release.

## Release versioning

The repository release line starts at `v2.0.0` and is calculated by
`ietf-tools/semver-action@v1` from conventional commits. Existing `v0.x` tags
remain as historical releases but are excluded from the new calculation
baseline. The Gestalt manifest, context-mode manifest and runtime package use
the same repository release version. Once `v2.0.0` exists, `feat` and
`feature` commits bump the minor version; `fix`, `bugfix`, `perf`, `refactor`,
`test`, and `tests` bump the patch version; and a conventional-commit
breaking-change marker bumps the major version. Other commit types do not
create a release.
