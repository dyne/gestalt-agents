# Writer delivery

## Writer communication

Keep ordinary progress visible through existing Mobile activity/progress and
audit channels where available. Do not send an extra root decision message for
positively identified progress-only work.
This does not install a runtime message filter.

Send blockers, user decisions/input, safety issues, unexpected failures,
candidate supersession, required projections and test requests immediately.
Unknown or mixed events are actionable; never infer progress-only status from
prose. Never hide decisions in progress. Preserve event order, audit
facts, user steering and required visible updates. Never delay these events,
attention, checkpoint reports or terminal reporting to batch messages.
Attention still requires the root's existing decision-table gate.

Send one stable candidate-bound evidence handoff per required test, L2 or review
boundary; remain idle. Urgent events do not replace it.
Reconnect duplicates retain their original identity
and do not create another action; conflicting or changed evidence is actionable.
Only verified pure stable handoffs may deduplicate by boundary. Distinct mixed,
unknown or malformed facts stay actionable despite equal boundary/evidence.
Missing or malformed identity cannot prove a reconnect duplicate.

If the existing progress route is unavailable or unverified, retain bounded
visible commentary and necessary root updates.
Do not silently discard progress, suppress unknown events or invent a channel.
With a timeout-only wait, use a supported long same-turn wait;
recheck actionable changes without nudging the writer or inspecting an unstable
diff. Reduced scripted messages alone do not prove fewer model wakes.

## Stable handoffs

Send one candidate-bound report for that required boundary. Keep the
event/boundary identity and ordered audit reference; an urgent decision is
delivered immediately, not held for this packet. Reuse an identical reconnect
packet only with its original identity. Changed or conflicting packets require
inspection. This contract never suppresses required user-facing updates or
grants review authority.
