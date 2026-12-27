# Candidate-matched visual comparison

Use this protocol when comparing full-image and artifact-first review. Load the
[visual handoff](visual-evidence.md) first. Qualification fixtures and live model
trials have different evidence: neither can substitute for the other.

## Freeze and trial admission

Freeze source candidate including dirty inputs, toolchain, suite, target,
fixture manifest digest, assertion revisions, event sequence and role settings.
Use the same writer first pass in both arms. Change only supervisor retrieval;
writer-side changes require a separate arm. Use opaque case IDs, randomized case
order within each matched pair and alternating arm order across repetitions.
Keep the pilot answer key, expected results and pixel oracle out of live trial
contexts until both arms settle and scoring starts. Live arms require authorized
fresh contexts with matched effective model settings. Record observed admission;
configured settings alone cannot prove effective use. Never launch another model
or reviewer without existing authorization.

After the first pass, change one assertion criterion and repeat. Reuse identical
unrelated evidence with unchanged provenance, revalidate its availability and
digests, and inspect the changed assertion again. Record writer/root misses,
false alarms, unresolved assertions, escalations and disagreements against the
separate key. Preserve failed, incomplete and cancelled trials and their partial
artifacts. Reconnect cannot refresh stale results or make ambiguity disappear.
Freeze each phase's expected assertion revision and original-view requirement
separately from submitted reports. Bind scoring and reuse to those criteria;
a stale revision or substituted preview stays unresolved. Record the criteria
digest with the observations so independent rescoring uses the same phase.
Apply artifact confinement before reading bytes or giving them to an observer;
outside paths and symlinks fail the trial before observation.

## Cost and uncertainty

Record per-role requests, total input, cached input, uncached input, output,
elapsed time to decision, repeated original views, test submissions, status
requests and missed/duplicate actions. Keep preview generation, verification,
scoring and recovery costs visible; report paired observations and spread.
Pixel counts and PNG bytes describe transport only. Root/child roles in an
offline replay are scripted adapters, not observations of actual model usage.

Mobile's `src/server/platform/codex/tool-efficiency-facts.ts` projects
`thread/tokenUsage/updated` into `providerUsage` facts. Its
`src/server/features/agent-activity/tool-efficiency.ts` defines identity and
`total`/`last` token measurements. Match session, runtime, physical thread, actor,
trial and start/end boundaries. Subtract cumulative `total` start from end once
per thread; never add `last` or count reasoning output twice. Cached input is a
subset of input; derive uncached input by subtraction. Missing fields, reset or
ambiguous counters stay unknown. ProviderUsageFact has no request count: that
requires its own matched cumulative capture. A root-only sample in
`src/server/platform/codex/session-runtime.ts` cannot establish combined usage.
Sum a field only with complete distinct writer/root thread coverage for the same
session/runtime/trial. Counter arithmetic validates neither capture authority nor
live model adherence; the root independently verifies the source evidence.
Aggregate by validating each role's actual start/end captures and recomputing its
delta. Never accept a relabeled precomputed delta as child evidence. Reject blank
trial identities and missing, malformed or duplicate actor captures; root and child
must have independently verified distinct physical threads.

If fresh trial access or actor counters are unavailable, record the exact gap,
leave model quality, provider totals and token savings unverified, and complete
the available offline qualification. Keep Linux qualification independent of
remote delivery. Add native Windows observation at terminal review only with a
matching native run. A separate vision-model comparison needs explicit approval.

## Offline reproduction

Generate the L1.1 fixture matrix in an authorized task directory, then run:

```sh
python3 tests/plugins/gestalt/visual-comparison.py /authorized/task/visual-v1 /authorized/task/comparison --repetitions 4
bash tests/plugins/gestalt/test-evidence-contract.sh
bash tests/plugins/gestalt/test-instruction-contract.sh
```

The command runs a **scripted pixel oracle**, without a provider. It writes
digest-bound per-role observations separately, reads the key after both arms
settle, records four alternating pairs and reports actual local retrieval/scoring
time and its spread. The second pass requires an original for one changed
progress assertion; the other 71 stay reusable. Every badge assertion needs its
parent outside the preview. This conservative implementation fetches full parents
for escalation, so artifact-first adds previews when every badge is required.
Report that regression. Narrow parent-region retrieval would need a separately
qualified arm. Live provider counters, effective settings, fresh-context receipt
and native Windows evidence remain null in the offline report.

`usage_delta` and `combined_usage` exercise Mobile-compatible cumulative captures
with explicit uncertainty. Their synthetic tests do not supply live counters.
The CLI retains trial status and partial artifacts on failure or cancellation.
Source contracts do not establish installed delivery or observed model adoption.
Recommend a new default only after matched live evidence shows less whole-workflow
work with equal coverage, no missed required defect/decision and unchanged
authority. Otherwise retain the working full-image fallback.
