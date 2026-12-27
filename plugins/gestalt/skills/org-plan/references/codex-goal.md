# Supervision with an active Codex goal

## Activation

The supervisor checks the plan binding before using this guide. In Mobile require
`driver: codexGoal` and `goalStatus: active` in current health. In standalone
CLI require an active native goal for this exact plan. A setting, tool presence
or unrelated thread goal cannot activate this path. Give the assigned executor
the path to this supplement for the active goal only. Executors follow the
handoff and evidence rules on that assignment. Only the supervisor checks
goal status, manages waits and makes review decisions.

If the goal pauses, blocks, reaches its limit, conflicts or becomes unavailable,
respect that state. Never start Autopilot as a fallback. Recheck the binding
and active status on resume. For an Autopilot session use only the ordinary
[supervised execution contract](supervised-execution.md).

## Actionable wakes

Follow the shared supervised execution contract for startup, ownership, model
policy, evidence, review, attention and every checkpoint. In goal mode these
wait and continuation instructions replace Autopilot leases and scheduling.
After a recorded checkpoint send the one required final immediately. Resume
only in the next authorized turn. Do not create a second goal.

With an active Codex goal, Codex owns continuation after a report. While
the assigned writer is working and no decision is due, use `wait_agent` with
a long timeout in the same turn. A progress message or timeout alone needs
no diff inspection, status nudge or `followup_task`. Resume waiting after
checking for actionable changes. Handle blockers, failures, user input,
required projections, test requests and process results immediately.
For host tests, use the shared [writer run handoff](writer-tests.md); a host
Autopilot wait lease is not a goal-mode same-turn wait.
Never end a turn merely to trigger goal continuation.
If the event wait is unavailable, use a supported bounded same-turn wait and
reassess the existing writer. A timeout does not authorize replacement.
Apply the shared [writer communication](supervised-execution.md#writer-communication)
rules at the sender; unknown/mixed events and required updates remain immediate.
These instructions cannot add event filtering to a timeout-only wait.

## Evidence and review loop

- Request a stable handoff at each required boundary. The writer finishes
  edits and checks, reports once and stays idle. Defer detailed diff inspection
  until then. Verify the candidate against the base, HEAD, dirty digest and
  untracked deliverables. If it changes during review, invalidate affected
  findings and checks. Reconfirm identity before deciding.
- Batch all known findings and missing evidence for that candidate into one
  bounded `followup_task` to the same executor when idle. Include the required
  checks and next reporting boundary. Keep urgent interventions immediate.
  Never combine separate checkpoint, acceptance or commit decisions.

## Reporting evidence ownership

Both roles use Context Mode before returning large or uncertain output.
Capture native Git diffs, tests and logs once. Summarize scope, failures and
locators within 2048 UTF-8 bytes and retain the original. Check the ledger
and reuse unchanged evidence with its original time. Retrieve only changed
sections and affected dependencies when identity and coverage are known.
Missing or conflicting evidence requires fresh inspection. Preserve native
governing and pre-edit reads, independent verification, complete L1 review
and all required tests. Summaries guide inspection and cannot prove coverage.
If unavailable, follow the shared capture fallback. Preserve complete failure
evidence and keep raw logs out of the conversation.
