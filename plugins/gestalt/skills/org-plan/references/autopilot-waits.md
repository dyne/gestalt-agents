# Autopilot only

## One-shot long-wait lease

After dispatching or observing known long work, register its lease as soon as
there is no immediate supervision action. Call `gestalt_autopilot_wait_lease`
with version 2, unique
`reportId` and `leaseId` values, the smallest relevant `wakeConditions`, and
`maxWaitMs` between 60000 and 86400000. The first matching observable event or
the deadline resumes normal Autopilot control. This is one episode, not a pulse
policy change. If the wait remains justified after that later turn begins, the
root must reassess it and explicitly register another episode.
An accepted lease yield is a legal disposition, not failed progress. Expiry
alone is not a bug: inspect the current result and reassess the next action.

| Lease outcome | Required root action |
| --- | --- |
| `accepted:true` | Yield for this one episode; reassess after wake/deadline. |
| `unavailable` or `accepted:false` | Inspect current state; continue supervision in the same turn, following up the same executor immediately when delegated work is next. |
| `wakeAlreadySatisfied` | Inspect current executor report and state; continue in the same turn. Do not retry the lease: the event is already actionable. |

For long L2 or subagent work, choose `executorChanged`. For a long observable
process, choose its process wake conditions. Do not use the lease for ordinary
work, to mask a stalled executor,
or when any immediate supervision action exists.
Never use a wait lease to await a checkpoint boundary or its continuation.

Follow [test targets](test-targets.md#github-actions) for fine-grained PATs.
For authorized PR checks with Checks access start the [event watcher](test-targets.md) as an
owned foreground process. If events are unavailable, fall back to:

```sh
gh pr checks <PR> --watch --interval 30 --fail-fast
```

Give the command only a short initial execution yield. If still running under Autopilot,
register the version 2 lease with `processExited` and
`processResultAvailable`, plus a realistic safety deadline. When the watcher
exits, read that same process result and continue the lifecycle. Mobile neither
holds GitHub credentials nor implements a parallel GitHub polling loop.
Version 1 remains only for legacy compatibility when Mobile explicitly requests
it.
