# context-mode fork and origin

- Upstream repository: https://github.com/mksglu/context-mode
- Upstream branch: `codex-hardening`
- Imported commit: `4b1348d4bba530d26cfc73181a0c2f263923e334`
- Describe: `v1.0.169-56-g4b1348d`
- Upstream package version: `1.0.169`
- License: Elastic-2.0
- Import date: 2026-07-22

Gestalt maintains this fork directly in `plugins/context-mode/` and releases it
with Gestalt Agents. The details above record the original import. The plugin
manifest and runtime package carry the current version.

## Gestalt changes

- Retired the import script and upstream comparison. The plugin links to
  Gestalt's maintained source and retains the original author and license.
  Release checks compare local source before and after the version bump.
- Removed the standalone self-updater, the MCP fallback installer and the npm
  version poll from the server and diagnostics. Both upgrade entrypoints now
  explain local Gestalt repair. Replaced self-update tests with checks for
  offline operation, repair guidance and response accounting without update
  notices.

- Aligns Codex's routing template, live session and child reminder, and HTTP
  redirect guidance. Silent downloads to an explicit file use native
  execution. Document research uses the indexer. The Codex hook recognizes
  quoted stdout aliases in flagged output or shell redirects.
  The managed Codex SubagentStart hook emits the same bounded routing reminder
  without loading session memory or repeating the Gestalt bootstrap.

- Captures native foreground command output in private workspace scratch,
  returning the original exit status, log path, and a bounded diagnostic
  locator. Codex refreshes the routing reminder on interactive prompts and
  compaction recovery. Adds read-only checkout and CMake scope discovery for
  Git, Serena query paths, compilation databases, and CTest.

- Routes managed executor scripts, fetched data and temporary databases to
  workspace session storage. Adds `context-mode task-dir` for isolated task
  files and checkouts. Codex session and child reminders direct agents to remove
  spent task files after last use and preserve undelivered work and session owners.
  Reminders require durable workspace copies of deliverables and verification
  that their symlink targets survive removal of scratch and OS temp.
  Adds a read-only Unix `task-usage` command to rank workspace scratch directories
  and the calling session's bound runtime by allocated KiB.
  Subprocess temporary variables and readiness sentinels retain their runtime binding.

- Runtime setup now accepts the call-scoped asynchronous command context owned
  by Agents setup API v1. Host filesystem staging, manifest validation and
  publication remain in the orchestrator; npm/Bun, dependency installer JS,
  native SQLite verification and the TypeScript/esbuild worker use the injected
  external-command capability. The standalone default retains direct-child
  compatibility without claiming complete-tree absence. Managed unknown lifetime
  retains stages, backups, snapshots and fenced locks even after owner PID death.
  The runtime payload manifest includes its command-context and native-command
  dependencies; a same-version older payload must be prepared again.

- Configured Codex hook commands now use fixed Node source and a base64-encoded
  launcher path, preserving hook-event argv and stdin on POSIX shells, cmd and
  PowerShell. Paths containing spaces, Unicode and shell metacharacters remain
  data; no Bash, POSIX colon command or platform-specific path quoting is needed.
  Managed-hook recognition and unrelated hook preservation remain unchanged.
  The original strict npm-shim recognizer additionally accepts Gestalt's complete
  quoted-directory variant; it still never interprets arbitrary batch source.

- Resolves the build and bundle-assertion CLI entry files physically before
  deciding whether to execute them. macOS `/var` aliases, Unix symlinks and
  Windows junctions can no longer turn those commands into successful no-ops.
  Library imports through unrelated entrypoints, eval and stdin remain inert.
  Native preparation regressions require artifact creation and missing-bundle
  rejection through an aliased path. The concurrent nested MCP smoke retains
  both installer waits and reaps both children before removing fixture scratch.

- Makes explicit runtime preparation execute npm's standard Node shims with
  native argv instead of evaluating batch files through a shell. The original
  bounded recognizer checks complete npm cmd-shim forms (npm 11.19.1,
  cmd-shim 8.0.0); unknown forms fail explicitly. Runtime dependency installation
  disables lifecycle scripts and explicitly invokes only the required esbuild
  installer and better-sqlite3 prebuilt installer through Node argv. No native
  compiler fallback is attempted. The locked esbuild optional platform binary
  must exist before its installer runs, preventing shell-based npm repair.
  TypeScript and the shared esbuild bundle owner also use direct Node entrypoints.
  These changes avoid npm batch dispatch truncating metacharacter-containing
  runtime paths and leave global npm policy unchanged. Inherited managed scratch context and TMP variables
  remain intact; standalone preparation keeps its destination-local temporary
  directory. The command utility is packaged here because the external runtime
  is independent of the separately installable Gestalt plugin.

- Reconciles Codex TOML as byte-preserving logical records instead of deleting
  physical-line sections. Managed registration replacement retains standalone
  operator comments, unrelated values, mixed line endings and trailing bytes;
  repeated configuration remains stable. Quoted/multiline values and nested
  array delimiters cannot introduce false table boundaries. Unsupported or
  ambiguous managed syntax is rejected before launchers, TOML or hooks are
  written. Decoded path-prefix checks also reject sealed inline/dotted parents,
  array parents and table forms that conflict with generated controlled fields;
  unrelated sibling tables and supported child environment tables remain intact.
  This bounded lexical editor is not a general TOML semantic validator;
  supported registration, approval and hook settings remain unchanged.

- Retires Xerj assumptions from the offline adoption harness: useful lexical
  discovery is `native/search`, while verified Serena symbol/reference work and
  native fallback retain their separate evidence requirements. Regression
  fixtures reject the retired provider operation. No provider is dispatched,
  dependency upgraded or historical measurement rebased. The read-only Mobile
  compatibility fixture is refreshed from `ea8ad34ac93930d39fb8230cb262625fe48b47eb`
  to accepted removal commit `03a9682f71b03d9a77ed7f01c7b5196acc196a55`;
  readiness and efficiency bytes are unchanged, and startup guidance no longer
  tests the removed server as an available optional integration.

- Adds a read-only structural adoption-report validation command to the existing
  model-trial harness. Requires explicit root/executor/solo observations or
  missing prerequisites, outcome/tool evidence, nullable usage and unverified
  installation equivalence; rejects nested payload fields and fixture references
  relabelled real, including whitespace-padded references. Requires ISO UTC
  observation timestamps; preserves fractional observed provider latency and
  integer token counts. Existing comparison import rejects embedded fake data labelled
  live while retaining unauthenticated external-reference import compatibility.
  Documents repeatable trials and current missing live dispatcher prerequisites.
  Validation never dispatches providers or authenticates referenced evidence.
  Shared CLI JSON parsing emits a static input-invalid diagnostic for malformed
  content, suppressing parser excerpts while retaining filesystem errors.

- Removes inherited batch accounting preloads and execution FS/network API
  patches. Application stdout/stderr, nested child exit status and literal
  `__CM_FS__`/`__CM_NET__` text remain application data, including partial output.
  Registered batches add no `NODE_OPTIONS`; explicit caller prefixes and safe
  environment restrictions retain their existing contracts. Async JS/TS wrapping
  and managed execution/borrower/group shutdown protection remain intact.
  Sandbox read bytes are unobserved (`null`, scope `unavailable`), not measured
  zero. Schema 3 `kept_out` and `total_processed` remain known lower bounds:
  indexed/cache bytes, plus known returned bytes for the latter, excluding
  unobserved sandbox input; token/dollar savings and comparisons remain null.
  Default release tests include nested stream/status, literal marker, JS/TS,
  parallel, timeout and cleanup regressions plus a packaged synthetic validator.
  When a managed scratch context is inherited, Vitest schedules files serially
  because their nested fixture owners share the live ancestor containment fence.
  Standalone file parallelism, within-file concurrency assertions, owner paths
  and production locking/release behavior remain unchanged.

- Runs the CI overhead entrypoint, its isolated frozen-corpus worker and its
  CLI regressions, fake-model CLI tests and bounded-review CLI tests through
  the installed tsx Node loader instead of the tsx CLI's
  length-limited IPC socket. Keeps inherited scratch paths, corpus isolation,
  benchmark arguments and quality/budget assertions intact; loader URLs and
  script paths preserve spaces. No runtime execution or scratch policy changes.

- Publishes delegated v1 execution borrower leases before generated scratch or
  child startup, using Mobile/Launcher containment and owner fences. Tracks all
  managed runtime/compiler groups independently of foreground/background results;
  release requires positive group absence. Bounded asynchronous MCP shutdown
  retains durable protection after crashes, unknown release or early force-stop.
  Does not allocate primary owners, reclaim uncertain claims or grant cleanup
  authority; standalone behavior and persistent storage remain unchanged.

- Consumes Gestalt's shared v1 session/service scratch locator with canonical
  path, no-link, UID/private-mode, marker and active primary-lease validation.
  Routes executor children, transient preload/fetch output, temporary databases,
  upgrade/probe scratch, hook markers and readiness producer/consumer through
  the validated owner; present-invalid context fails visibly. Preserves the
  legacy no-context OS-temp discovery and operator fallbacks, persistent
  workspace databases/evidence and destination-local installation staging.
  Managed crash leftovers are retained instead of PID-only temporary DB sweeps.
  Quotes batch preloads and uses the installed tsx Node loader for managed
  TypeScript without the CLI's length-limited Unix socket; Bun and standalone
  runtime selection remain unchanged. Ships the resolver as a required runtime
  input, adds conditional SessionStart/subagent guidance and exact four-variable
  native MCP forwarding, and includes scratch regressions in the default suite.

- Shares an ownership-safe directory-lock protocol between runtime installation
  and preparation. Acquisition uses exclusive directory creation; unique owner
  records prevent stale cleanup from deleting a successor. Legacy PID records
  are converted within the locked directory and the actual moved contents are
  checked before dead-owner recovery. Only ESRCH establishes death; age,
  permission failures and incomplete metadata never permit takeover. A failed
  owner-file unlink never authorizes directory removal. Unknown empty locks
  after interrupted publication/release fail closed with bounded wait guidance.
  The new lock helper is included in package and prepared-runtime inventories;
  isolated process regressions cover initialization, successor interleavings,
  concurrent builders, failures and interrupted-owner recovery. Synchronizes
  npm lockfile root version metadata with the downstream package version and
  refreshes the frozen benchmark's lock digest for that metadata-only change;
  dependency versions, corpus bytes and expected benchmark values are unchanged.

- Adds offline composed retrieval/evidence scenarios and controlled paired-cost
  checks to the existing overhead harness. Synthetic routing actors exercise
  provenance, semantic references and fallback boundaries; real evidence
  adapters preserve failure identities through authorized bounded retrieval.
  Comparisons include discovery/schema envelopes and expose per-case byte/call
  regressions, unknown coverage and descriptive timing without model-adherence
  or guaranteed-savings claims. A read-only compatibility check pins accepted
  Mobile contract bytes without retaining private checkout paths in fixtures.

- Aligns query field descriptions with the smallest sufficient related set and
  focused followups rather than fixed broad-query counts or one-shot collection.
  Validates published source-window and continuation examples against current
  source-map, evidence and registered search schemas. Gestalt routing instructions
  distinguish routine byte budgets, authorized overflow and native edit authority.

- Defines complete executor review packets and independent root-observation
  comparison, including source/diff/report/raw-test digest checks, required-check
  inventories, first failures, risks and recomputed deltas. A bounded native
  helper retains complete result artifacts and expands changed/contradictory
  evidence only. Read denies remain enforced; unavailable evidence stays
  uncertain. Readiness never grants lifecycle acceptance or proves witness/CI
  freshness. Tests plant changed candidates, forged hashes and hidden failures.

- Reuses current-authorized, digest-verified evidence captures and bounded
  runtime parses while preserving original observations and isolating changed
  execution/redaction contexts. Cached or transferred CI success requires a
  remote refresh; local digest validity never establishes remote freshness or
  candidate approval. Explicit local recapture follows a caller-run check.
  Adds bounded selected-failure followups with verified source references and
  full-report locators, without reconstructing unrelated diagnostic sections.

- Persists source-map snapshots and range findings/questions/references in the
  existing workspace content database, with searchable navigation metadata.
  Adds bounded current-source/delta retrieval, stale/moved detection, explicit
  wider context, and content-bound pages that reauthorize live bytes. Source
  and index failures stay explicit; saved notes never replace current pre-edit
  inspection. Conservative ordered line anchors preserve every differing gap.

- Adds repository/path/content source revisions and versioned result keys for
  declared candidate SHA/branch/dirty scope, dependency/config and environment
  digests, exact command/cwd/exit, and CI run/attempt/job. Missing identities
  fail closed. Relevant-entry manifests include untracked files and deletions;
  their caller must enumerate and independently verify the complete scope.
  Every ingestion reauthorizes current source bytes before exposing identities.
  Keys establish identity only, never freshness, independent review or approval.

- Bounds complete execute/file/batch/search MCP envelopes to 2048 UTF-8 bytes
  after decorations; explicit budgets span 1024–65536 bytes. Keeps complete
  authorized evidence behind digest-verified workspace/session continuation
  pages, with explicit unavailable/partial state on storage or capture failure.
  Routine executable-source echoes become operation/language/source digests,
  truthful nullable execution states and audit references. Explicit audit views
  stay bounded; native permission review and retrieval authorization remain.
- Deduplicates overlapping query windows by source revision and range while
  retaining matched-query attribution, chunk-local lines and source locators.
  Independent failure IDs and raw diagnostics remain recoverable even when
  intent summaries, snippets or outer envelopes omit them. Regression coverage
  includes actual MCP transport, restart, denies, Unicode and storage failure.
  The frozen payload benchmark records routine bytes separately from complete
  overflow/audit retrieval costs without changing planted inputs or expectations.

- Adds provider-counter accounting with source-scoped capture identities,
  explicit per-counter coverage across gaps/resets, and unknown quota. Measures
  MCP result JSON fields once after registered handlers return, including
  structured content and explicit error flags. Persists only numeric metadata,
  unique capture IDs and digests; unmeasurable observations remain null through
  analytics. Host rendering/transport framing, nested calls and delivery lack
  authoritative runtime visibility and remain estimates or explicitly unknown.
  Integration tests exercise the production wrapper, registered handlers,
  persistence and analytics with independently authored UTF-8 envelopes.
- Replaces the legacy `ctx_stats` savings narrative with a 2048-byte metrics
  summary, explicit coverage and null quota/savings when no compatible comparison
  exists. Retains full metrics behind session-scoped, digest-verified overflow
  pages that honor native Read denies and reject changed or symlinked artifacts.
  Raw provider counters are captured locally through the existing Codex Stop
  hook without forwarding conversations, collapsing missing fields or adding
  reasoning to output. Legacy pricing records remain excluded from raw coverage.
  Advances the stats sidecar to schema 3: byte counts are known lower bounds;
  incomparable token/dollar savings stay null, and obsolete lifetime estimation
  scans are removed from the response hot path.

- Adds `ctx_test_evidence` for authenticated argv-only `gh` capture and
  authorized local test ingestion, deterministic format adapters, private
  digest-bound manifests, scoped indexing and 2048-byte reports/followups.
  Preserves native permission hooks and represents incomplete, unsupported,
  contradictory and run-scoped artifact evidence explicitly. The server's
  tool wrapper forwards cancellation context to registered handlers.
  Normalizes raw GitHub API timestamp envelopes without changing source line
  locators, and validates JUnit counters at every nested suite scope. Packaged
  transport tests and remote benchmark cases use timestamped API log fixtures.
- Reuses digest-verified terminal GitHub captures within runtime evidence scope,
  with explicit refresh and original observation timestamps. Coalesces identical
  concurrent captures with independently cancellable subscribers, fencing cache
  writes and joins when refresh invalidates earlier work. Stable source
  identities include selected run/attempt/SHA/job/artifact or canonical local
  path and content digest; index reuse stays within each receiving session.
  Authorized manifest transfer rechecks source access and reindexes locally.
- Adds a metrics-only synthetic evidence benchmark with correctness, payload,
  followup overhead, fetch/index reuse and rerun gates. Its baseline is an
  uncached raw workflow; it makes no billing or model-latency claims.
- Retains only Codex plugin manifests, configuration, hook entrypoints, and
  user-facing documentation. Other host packaging, configuration, hook
  wrappers, website content, and release automation are omitted.
- Replaces the self-healing first-run launcher with a small `start.mjs` that
  resolves one replaceable external runtime, performs a read-only artifact
  preflight, and starts its `server.bundle.mjs`.
- Adds `scripts/prepare-runtime.mjs` for explicit locked dependency install,
  type-checking, bundle creation, validation, and preparation-manifest creation.
- Adds a staged external-runtime installer at
  `${GESTALT_HOME:-$HOME/.gestalt}/runtime/context-mode`, with version, platform,
  architecture, and Node ABI checked through the preparation manifest. Verified
  replacements remove the previous runtime and legacy version-directory tree;
  failed builds preserve the prior installation. It canonicalizes CLI entrypoint paths so symlinked marketplace or
  temporary directories still run preparation. This avoids dependence on
  Codex's replaceable plugin cache.
- Routes Codex hooks through a cache-local launcher into the external runtime.
- Adds an idempotent Codex integration reconciler. Marketplace setup and a
  legacy plugin `SessionStart` hook repair native MCP registration, stable-hook
  enablement, user-level hook launchers, and incomplete older installations
  while preserving unrelated TOML and JSON entries.
- Disables the plugin manifest contribution after installing its package and
  registers a native workspace-inheriting MCP launcher instead. This works
  around current Codex builds omitting session/workspace variables from plugin
  MCP child environments without starting duplicate servers or hooks.
- Treats Codex stable hooks as enabled when no explicit feature override exists,
  and recognizes the context-mode plugin under any Codex marketplace name.
- Validates plugin-provided hooks at Codex's conventional `hooks/hooks.json`
  path and accepts version-matched external-runtime and marketplace roots.
- Rejects Bun commands that exist on disk or PATH but fail a version probe,
  preventing broken package-manager shims from being selected for execution.
- Recovers a missing `CODEX_HOME` from Codex's installed plugin-cache path so
  MCP diagnostics, storage, and hooks stay inside the selected profile.
  MCP and hook entrypoints never build or repair the package.
- Hardens the spawned MCP doctor probe against bridge-only lifecycle state and
  one transient clean exit. Recovered probes remain visible as warnings, while
  persistent failures include launcher, child PID, and shutdown diagnostics.
- Moves the eight rewritten routing and command skills into the Gestalt plugin,
  giving Codex one provider for skill listing and enable/disable controls.
- Removes upstream self-update as a supported Gestalt repair path. Local repair
  may only use the versioned package shipped by this repository; the Codex
  integration reconciler rejects non-versioned or package-version-mismatched
  cache roots so test fixtures cannot replace the live MCP launcher.
- Keeps the upstream TypeScript adapter registry for now because server and CLI
  compilation share it. It is implementation residue, not a supported-host
  promise; extracting a Codex-only core is a separate architectural change.

- Canonicalizes evidence-test temporary roots before constructing read policies,
  so symlinked macOS temporary directories retain the same authorization checks.

- Preserves supplied command exits and original observation timestamps across
  evidence transfers, records transfer time separately, and validates complete
  numeric TAP coverage before asserting certainty.
- Verifies paginated report bytes against a bounded cache of chunk digests,
  avoiding repeated full-report hashing while detecting changed reports.
- Resolves evidence candidates before containment and checks deny rules on both
  supplied and canonical paths; uses native separators for terminal-cache roots.

- Freezes an invented model-payload corpus with independent byte/counter
  expectations, source digests, the actual workspace baseline revision and
  dependency/environment identities. Replays production handlers in isolated
  baseline/candidate processes, counts overflow requests and envelopes, and
  keeps unsupported baseline measurements or serialization failures unknown.

- Keeps the tier-2 smoke assertion compatible with schema 3 null savings and
  restores legacy counters only for the authoritative Codex session, preserving
  unknown identity instead of borrowing the newest sibling session.

## Verification and runtime history

The downstream acceptance runner repeats frozen production-handler comparisons,
gates the declared broad-plus-overlap retrieval denominator, preserves full
overflow/audit costs and rejects changed identities or lost findings. Scheduler
and configured-model-policy evidence is a separately pinned Mobile fixture gate;
payload savings never establish live model/quota or runtime-enforcement savings.
The repository-only model-trial harness reuses the Org comparison validator,
generates fixed fake-provider records with retry/reviewer costs and failure
evidence, and imports records read-only for coverage-aware distributions. It has
no live dispatch adapter; quota stays unobserved in synthetic runs.
Its model identifier regressions accept general bounded identifiers for read-only
analysis, reject malformed identifiers, and preserve the no-dispatch contract;
they do not impose a fixed model allowlist or establish runtime availability.
The downstream CI overhead gate keeps strict response/retrieval contracts while
reporting instruction growth against fixed references: above 5% warns, rounded
hard ceilings with headroom fail. Shared role/profile limits replace competing
file limits and historical instruction-shrink assertions. Reference or ceiling
increases require amendment metadata for PR review against the supplied base.
Complete measurements, warnings and failures are retained on success and failure
behind a bounded summary; warning-only runs remain successful. Its
invented wake-trace contract supplements Mobile's owning production tests and
does not simulate runtime scheduling.
Its temporary artifact scope is canonicalized for macOS symlinked temporary
directories, with a CLI regression case. Live provenance tests await server
termination before removing their workspace to avoid teardown write races.
Provenance, overflow, query-window, response-budget, and response-accounting
test fixtures also canonicalize temporary roots before constructing authorized
workspace and artifact paths, including in the live-server tests.

The managed temporary-context consumer accepts both the original v1 layout and
Mobile's v2 short runtime roots. It validates the workspace ownership record,
private physical runtime directory, inode identity and matching runtime marker
before forwarding temporary paths or starting execution. V2 payloads and MCP
readiness sentinels use the short runtime root, while borrower leases and owner
fences stay with the durable workspace record. Nested owner validation retains
each ancestor's version and runtime binding; no consumer grants cleanup authority.
Borrower writes also hold the shared workspace publication fence used by
Mobile/Launcher cleanup. Containment discovery follows external runtime roots
back to their durable owners and checks logical parent publication before and
after writes. Native Node, shell and Python socket exchange and v1/v2 MCP
restart coverage exercise these producer/consumer boundaries.

## Maintaining the fork

Stage reviewed edits and run `bash tests/plugins/context-mode/test-source-integrity.sh`,
then `bash tests/run.sh` and `git diff --check`. The release builder verifies
the ZIP against a freshly generated local inventory, including executable
modes. There is no separate list of checksums to maintain.
