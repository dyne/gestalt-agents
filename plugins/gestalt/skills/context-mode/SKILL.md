---
name: context-mode
description: Route large or uncertain command, file, test, log, API, documentation, browser, and MCP output through context-mode so only derived findings enter the conversation. Use for GitHub operations, output analysis, filtering, counting, searching, indexing, or summarizing; keep edits and governing instruction reads on native tools.
---

# Context Mode

Keep large data out of the conversation while preserving complete evidence for
analysis.

## Routing contract

Read [account routing](references/account-routing.md) before GitHub or commit
operations; if unavailable, stop those affected operations. Unknown GitHub
workspace authority stops all remote operations. Authorized local host commits
remain independent of GitHub selection, including offline. Try the GitHub app
first for every GitHub read and write only when verified compatible. With known
managed scope, skip an unverifiable or
mismatched app and use independently authorized scoped operations if available.
Use `gh` for event listening or capabilities the app lacks only under that
contract's established legacy or verified scoped transport rules. Respect denials:
stop the affected operation without an alternate route. Verify
remote state before retrying an uncertain write. Keep local Git operations native.
For authorized commits use `gestalt_git_commit` when available. If absent or
NOT_CONFIGURED, use Git with inherited settings only when the contract permits.
Never bypass signing failures. Push the exact commit object only with permission.

Keep governing/pre-edit reads and ordinary filesystem writes native. Route
source discovery and large or uncertain evidence by intent below.

1. Use an available native reader for small bounded reads and always for
   governing `AGENTS.md`, selected `SKILL.md`, plugin manifests, and a file
   before editing it. This is pre-edit inspection, not large-file analysis.
2. Prefer native `apply_patch` for ordinary source writes. Include context
   that identifies the intended occurrence. If the patch context is stale,
   reread the target before retrying. Use another exposed native editor when
   appropriate. Use native `exec_command` for mutations and bounded output.
   Use `write_stdin` only to continue a live native command session. Use
   `view_image` to inspect a local image. Do not use shell write tricks when a
   native editor is available.
3. Do not invent aliases. Use only exposed host names, including provider
   prefixes or native equivalents. Filter names/descriptions for the task, then
   inspect exact schemas only for chosen tools. Resolve needed names/argument
   fields once per valid session within this agent/runtime generation;
   invalidate cached resolution after reconnect, tool-set change or
   unavailable-tool errors. Inspect relevant fields instead of whole catalogs.
   Fresh children resolve independently; never inherit private parent bindings.
   Unavailable schemas use supported native fallback, never guessed arguments.
   Governing reads stay mandatory and native regardless of cached bindings.
4. Use context-mode for large or uncertain evidence. If it is unavailable,
   capture evidence outside the conversation and report only the command, exit
   status, counts, and smallest useful failure excerpt.
5. Print derived findings, not raw datasets. Include exact paths, identifiers,
   line numbers, values, and exit status needed to verify the conclusion.
6. Context-mode never authorizes a mutation, deletion, install, push, network
   call, or other external side effect. Ingestion/indexing store evidence only
   within already authorized runtime scope; source edits and Org mutations
   remain native operations.

Run noisy foreground builds, tests, and diagnostics with native
`context-mode capture -- COMMAND [ARG...]`. Standalone sessions pass
`--workspace ABS` before `--`. The command runs in the current directory and
returns its exit status and private log location without printing the log.
Use `ctx_execute_file` to analyze the log. A diagnostic byte offset, when
present, is a starting point for inspection. Keep background and
interactive work on the native process tools. When the CLI lacks capture,
redirect both streams to an owned log and keep the original exit status.

## Session scratch

Allocate one working directory per task with `context-mode task-dir`; use the
printed absolute path across repository changes and pass it to parallel agents.
If the command is outside PATH, use the installed wrapper at
`"${GESTALT_HOME:-$HOME/.gestalt}/bin/context-mode"`.
With `GESTALT_SESSION_TMP_CONTEXT` present this creates
`<workspace>/tmp/sessions/<ownerId>/task-*`; invalid context must fail visibly.
Without context, pass the selected absolute workspace to get `<workspace>/tmp/task-*`.
Put temporary clones, linked worktrees, patches, scripts, build output and logs
there. Write requested source, proofs of concept and deliverables directly in
the durable workspace or repository. Reserve OS temporary storage for data
that can disappear during or immediately after a run. A workspace symlink into
scratch or /tmp loses its contents when the target disappears. Copy the actual
files into the durable destination, check nested links, and verify there.
If the destination cannot hold the result, report the blocker and preserve
existing copies until a durable location is available.
Child agents and subprocesses inherit `GESTALT_SESSION_TMP_CONTEXT`, `TMPDIR`, `TMP`
and `TEMP`. Use validated TMPDIR for tools requiring short runtime/socket paths.
Retain the owning directory until Forget; stop/reopen keeps it. Source, Git
history, auth, installations, caches, profiles, indexes and workspace
`.gestalt/context-mode` databases/evidence stay persistent.

After a large build, test or checkout, check the task directory's disk usage
with `du -sh "$task_dir"` on Unix. For workspace disk pressure, run
`context-mode task-usage` (standalone: pass the absolute workspace) to rank
scratch directories by allocated KiB. Size alone cannot establish ownership.
Remove disposable outputs as soon as their last consumer finishes.
Review the remaining directory before task or Org Plan
completion, including after a failed attempt. Remove each clean linked worktree
after verifying its commits are delivered, using `git worktree remove` from
its owning repository before removing the task directory. Preserve dirty,
untracked, unpushed or otherwise undelivered work in a durable handoff and
report its path and size. Confirm required results are readable independently
of scratch before disposing of any task tree.
For disposable local clones use `git clone --no-local` to avoid shared hard links.

## Tool selection

For broad or repeated source discovery within one repository or across repositories,
use scoped `rg` and verify findings in current source. If `rg` is unavailable,
use another native text search. Preserve repository/path identities, including
shared aliases and dirty or untracked source. Confirm the requested scope and
current files before an absence claim. Continue the task using verified findings.
For recursive source searches and directory indexing, use the shared directory
suffixes from `gestalt source-excludes` when available. Reuse them for the same
manager version. Prune matching directories before descent and honor project
ignore files. On older managers, retain the tool's normal exclusions.
Keep precise
known-file lookups, governing reads, current-file verification, Git and writes
native. Use ready Serena for local symbol relationships and structured edits.
Analyze large evidence with context-mode. Use no tool-call quota or blanket grep
ban. Native discovery needs no optional service or index. When Serena is missing
or its needed operation is unverified, use native tools with the specific
limitation; do not repeat unchanged readiness probes.

| Need | Tool |
|---|---|
| Find files by name | Scope `fd` (or `fdfind`) to the target tree. Fall back to `rg --files` with a glob. |
| Read a known line range | Use a native range reader when exposed. Otherwise use a bounded, read-only shell command such as `sed -n '39,43p;43q' FILE`. |
| Read a JSON or YAML field | Select its key path with `jq` for JSON or `yq` for YAML, or another available parser for that format. |
| One uncertain or large command, API, test, build, or log analysis | `ctx_execute` |
| One large file analysis without loading it in full | `ctx_execute_file` |
| Several independent large inspections | `ctx_batch_execute` |
| GitHub Actions | Apply account routing. Use `ctx_test_evidence` for local logs or authorized missing evidence capabilities. |
| Durable local corpus for later retrieval | `ctx_index` |
| Indexed follow-up or session-memory query | `ctx_search` |
| External documentation to retrieve repeatedly | `ctx_fetch_and_index` |
| Inspect context-mode health, usage, or stored data | `ctx_doctor`, `ctx_stats`, `ctx_purge` |

Batch independent inspections; keep dependent checks and mutations sequential.
Run process-sensitive tests through native execution or the supported host test
runner, then analyze saved logs here. Prefer existing process/test-run waits to
clock polling; analysis tools do not execute or wait for CI on your behalf.
Inspect structured GitHub run/attempt/job status before fetching failed-job logs.
Reuse unchanged identity-bound captures; fetch affected logs after status,
attempt, candidate or artifact changes, retaining original observation times.

Use `ctx_test_evidence` with `operation: "local"` for saved logs and observed
command exits. Only when account routing permits existing `gh` authentication
and the app lacks required evidence, use `operation: "github"` with repository,
run and attempt. Managed scoped captures use `operation: "local"`; the evidence
helper does not establish credential compatibility.
Responses fit 2048 UTF-8 bytes. Retrieve overflow with `operation: "followup"`, its report ID and
`nextOffset`; use returned index sources for search. Unknown formats and
incomplete evidence remain uncertain. It does not run tests or wait for CI.
Completed GitHub captures reuse verified local bytes with their original
observation time; set `github.refresh: true` to revalidate remote state.
For an authorized shared report, use `operation: "reference"` with
`manifest: {path, sha256}`; it reauthorizes source reads and indexes in the
receiving session. A report ID alone grants no cross-session access.

## Output rules

- Target **2048 UTF-8 bytes** for routine analysis/search responses, including
  serialized metadata. In execute/file code, print derived findings: counts,
  first actionable failure, exact locators and references. Never dump raw
  catalogs, logs, JSON objects, pages or snapshots.
- Use the smallest sufficient set of related queries, starting with one when
  it answers the question. Scope `source` when known; use the default search
  `limit: 3`. Add focused queries after missing or contradictory results;
  there is no fixed query quota or one-shot restriction.
- For omitted evidence, retain complete authorized overflow and retrieve the
  failures/context needed for the decision. A preview is not full failure
  coverage; unavailable overflow remains incomplete evidence.
- For wider context, name the question, source/range and byte budget; then
  return to 2048 bytes. For exact budget/continuation/source-window fields,
  read [bounded retrieval](references/bounded-retrieval.md); use only exposed fields.
- Use `ctx_index(path: ...)` for large local content. Use inline `content` only
  for small text composed in the current request.

## Files and browser output

For one large-file question use `ctx_execute_file`; for repeated questions,
index its path once and query with scoped `ctx_search`. Reuse only identity-bound
artifacts; [bounded retrieval](references/bounded-retrieval.md#artifact-reuse)
defines provenance, invalidation and missing-source recovery. Native pre-edit
reads still apply.
Small bounded questions stay native when indexing or analysis would cost more
than reading the needed bytes. Report correctness, failure coverage and unknowns
alongside cost; keep overlapping wrapper/inner costs separate, never sum them.

An empty `rg` result does not establish absence: confirm the search root, ignored
paths and symlink targets. For a huge single-line JSON artifact, parse it into
bounded structural rows before retrieval; preserve the original file for later
questions. Gestalt traces use the
[capture and summary helpers](../self-debug/references/incident-capture.md).

When a browser or another tool can save output to a file, always request a
filename and process the saved file server-side:

```text
browser or data tool -> file -> ctx_execute_file(path)
                              or ctx_index(path) -> ctx_search
```

Do not pass a large tool response back through `ctx_index(content: ...)`; that
loads the same bytes into the conversation twice. See
[Browser workflows](./references/browser-workflows.md) when using Playwright
snapshots, console messages, or network requests.

## Org Plan execution

Context-mode transports evidence; it does not spawn agents, change plan state,
grant write ownership, or replace declared task skills.

- In solo execution, use it for large or uncertain reads and command output.
- In supervised execution, the executor returns concise evidence to the
  supervisor using Org's [evidence contract](../org-plan/references/evidence-report.md);
  the supervisor independently verifies it. Neither role relays raw logs upward.
- Treat every agent session as an independent context. Persist conclusions in
  the plan or a concise report instead of assuming another agent saw transient
  tool output.
- Plans may declare `$gestalt:context-mode` when relevant. It may also be used
  on demand without a declaration; governing routing requirements still apply.

## References

- [JavaScript and TypeScript patterns](./references/patterns-javascript.md)
- [Python patterns](./references/patterns-python.md)
- [Shell patterns](./references/patterns-shell.md)
- [Anti-patterns and common mistakes](./references/anti-patterns.md)
- [Browser workflows](./references/browser-workflows.md)
