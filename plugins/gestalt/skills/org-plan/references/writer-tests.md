# Writer test handoff

Load when an assigned writer needs a root-owned host test. This is a handoff,
not a second runner or permission to configure a remote target. Use the existing
configured suite and host API. Children cannot start, query or cancel runs.

## Request and settlement

1. The writer finishes edits, sends one bounded request containing the configured
   `suite`, candidate identity (repository, branch, HEAD/base and dirty digest
   including untracked deliverables), and assertion IDs/required coverage, then
   stays idle on that checkout until settlement. Reference an authorized
   digest-bound manifest when the request exceeds 2048 UTF-8 bytes. No commands,
   credentials, target selectors or new execution authority belong in it.
2. The root validates scope, current writer ownership, candidate and suite.
   Inspect the host fingerprint; retain its binding to the writer's Git identity.
   Submit once with a UUID `requestId`; retain requestId, runId, suite, candidate,
   attempt and writer before waiting. A duplicate request reuses the same binding.
   Recover an uncertain submission with the same requestId, never a new one.
   A changed candidate requires settlement/reconciliation of the prior run and a
   fresh validated request; it cannot inherit that run's pass.
   A terminal duplicate retrieves history without starting work. A fresh attempt
   needs an explicit new request after authoritative outcome reconciliation;
   cancellation requested alone does not confirm termination or permit retry.
3. Use the active driver's supported wait for that exact run. Host `wait` leases
   require enabled Autopilot: yield only on `accepted:true`; `accepted:false`
   means continue in the same turn and inspect the returned result. An active
   Codex goal uses its supported same-turn wait, never enabling Autopilot.
   Unavailable automatic continuation also stays in the same turn. Preserve
   Manual Off, attention and user steering; no wait grants dispatch authority.
4. On completion or reconnect, reconcile the retained runId before any retry.
   A different run or stale candidate cannot settle this request. Read the
   matching result once; duplicate delivery has no second action.
   Immutable terminal evidence cannot be replaced by a later conflicting pass;
   preserve the conflict as unresolved and reconcile before any new action.
   Return one settlement handoff to the same writer with run/attempt, initial/final candidate,
   state, exit/counts (unknown stays unknown), coverage, original observation time
   and scoped authorized artifact paths/digests/expiry. Stage only host-approved
   images and redacted findings; raw logs and credentials stay private. Verify
   staged copies against host records. Missing or invalid evidence is unresolved.
5. Resume the same writer for correction or inspection with usable failure IDs
   and evidence references. A corrected candidate starts a new attempt. Reuse an
   unchanged verified result only with identical candidate, suite/environment,
   assertion coverage and valid accessible evidence; retain its original time.
   Cancelled, interrupted, overflowed, stale, zero-coverage or invalidated results
   cannot satisfy a gate. Independent root acceptance and all plan gates remain.

## Bounded fallback

The event-capable path needs no routine model-driven remote status queries from
either role. A settlement read is evidence retrieval, not periodic monitoring.
Never replace writer polling with root SSH polling. If run events/waits are
unavailable, record the limitation once and use an authorized existing process
wait when available. Otherwise make at most one scoped status reconciliation
after a supported bounded same-turn wait per timeout/wake, for the retained
runId only. Use the configured deadline; if still unknown at that boundary,
reconcile its outcome and report it unverified rather than resubmitting or
starting an unbounded polling loop. The writer remains idle; a timeout grants
neither a pass nor replacement authority. Preserve the active driver's legal
disposition, required updates and urgent decisions throughout.
Persist each run's deadline and last reconciled wake across reconnect; a new
explicitly authorized attempt gets its own bounds.

## Qualification

`writer-test-handoff.py` and its tests replay synthetic runner events, comparing
per-role request/status counts with a polling control. They preserve failures,
candidate changes, duplicate requests and reconnect ambiguity. Counts describe
the scripted contract, not actual model wakes, provider usage, native Windows
delivery or installed instruction adoption. Retain the fallback until those
claims have matched runtime evidence.
