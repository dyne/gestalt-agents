# Model policy through handoff and recovery

For v1 dispatch use the [launch recipe](executor-launch.md) and
[effective settings gate](effective-settings.md).

## Authoring and packet

Existing v1 plans without an assurance keyword use disclosed configured compatibility.
Validate the requested pair, inherited permissions and writer identity. Missing runtime
receipts do not block ordinary supervision. Explicit runtime-attested assurance remains
strict: verify its receipt and revision before edits. Do not silently downgrade.
Requested settings alone do not prove execution; runtimeEnforcement remains false.

Use the [model selection contract](model-selection.md) to record and resolve both roles.

Keep one policy packet with the assignment and continuity evidence:

```text
Policy: {version}; L1 {position}/{id}; {exact model}/{explicit effort}.
Rationale: {selection rationale; advisory scores/explanations if used}.
Fallbacks: {exact ordered IDs or none}; trigger: {concrete escalation evidence}.
Necessity: {kind, why medium is inadequate, evidence, affected scope,
            return-to-medium condition; xhigh also scope reassessment}, or none.
Source: {current authoritative plan/section and complete policy reference/digest}.
Assurance: {configured or runtime-attested; explicit declaration or v1 migration}.
Admission: {validated launch recipe, controller child binding/epoch, observed
            settings/catalog/time and evidence reference; strict receipt only
            when runtime-attested}, preserving every unavailable field as unknown.
```

For lengthy handoffs, provide the complete packet reference with digest/size
and require the recipient to read it before edits. A bounded describe excerpt
is navigation, not the full rationale. Preserve scope, skills and gates.

## Continuation decisions

Read the current policy and packet once per relevant change/recovery. Preserve
exact choices and rationale on follow-up; omit no higher-effort exception.
Current Org/host evidence outranks retained assertions. Do not infer settings
from the supervisor, an old assignment, rejected review or retry count.

| Event | Required action |
| --- | --- |
| Compaction or resume | Resume the same executor; read the full current policy and its packet, compare choices/rationale, refresh the assurance check for the current child/epoch before edits. Configured mode revalidates launch settings and controller ownership; strict mode refreshes the effective handshake. Keep missing evidence unknown. |
| REJECT | Return unchanged findings to the same writer and same uncommitted diff; retain policy/necessity, repair and rerun gates. A rejection or retry alone never raises effort. |
| Dependency reopen | Use `suspend-reopen`/`resume`; preserve each L1 policy and rationale, one writer and dependency review gates. Refresh admission for resumed scope; never overwrite a dependency's choice with its consumer's. |
| Supervisor or user model/effort change | Hold affected dispatch and interrupt an active writer before changing settings. Record the exact L1 choice and rationale through the existing plan/resync workflow, validate catalog support and update the packet. In configured mode Mobile applies it to the same canonical writer's next turn; legacy follow-ups preserve the child's settings instead of repinning session defaults. Do not replace a writer merely to change its model, rewrite global profiles or silently substitute defaults. |

Lifecycle-only changes do not change selected model/effort. A stale or incomplete
packet requires bounded retrieval and current verification, not reconstruction
of a conversation. A genuinely observed mismatch blocks further edits until
safely resolved. In configured mode, missing runtime fields stay unknown and do
not create another approval prerequisite; strict mode still requires its full
receipt. Material replanning still follows existing authority;
no automatic agent replacement, task split or new progress approval is added.

## Effort decisions

Use any effort supported by the selected model. Preserve optional necessity
evidence when supplied. A higher effort alone needs no additional approval.
Model [comparisons](model-comparison.md) require explicit authorization.

## Supervisor and terminal reviewer

Supervisor settings are independent of each child's policy. A supervisor model,
effort or change cannot establish child effective settings or revise an L1.
Root review checks the exact current packet, assurance and requested/observed
evidence. Unsupported necessity or observed mismatches require correction.
Unknown settings do not imply attestation or prevent configured-mode review.

Use the [terminal review procedure](supervised-execution.md#terminal-whole-branch-review)
for the independent final reviewer. Keep its identity separate from L1 bindings.
