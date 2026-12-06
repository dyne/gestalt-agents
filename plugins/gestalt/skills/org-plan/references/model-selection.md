# L1 model selection rubric

Use as advisory guidance while the plan author selects each L1, before handoff. A selection is a hypothesis about
the lightest adequate model, validated by accepted outcomes and tests; model
names or lower response bytes alone do not establish savings. This rubric does
not change an installed profile or prove effective launch settings.

## Score the task

Record a score and task-specific explanation for each axis. Higher scores mean
more reasoning burden; test strength is scored as weakness.

| Axis | 0 | 1 | 2 |
| --- | --- | --- | --- |
| ambiguity | Exact requirements and known approach | Local investigation required | Competing interpretations or unresolved design |
| scope | Mechanical or trivial local edit | Bounded implementation in one component | Multiple interacting components |
| coupling | Independent change | One known interface | Coupled producers/consumers or protocols |
| correctnessRisk | Easily reversible, limited impact | Meaningful behavioral regression possible | Critical invariant or costly failure |
| testWeakness | Direct, deterministic acceptance checks | Some integration/manual evidence needed | Weak oracle or substantial untested behavior |

Start from **sol / medium** for general coding and bounded integration work.
Choose **luna** for mechanical edits with deterministic checks, **terra** when
visual understanding or computer interaction dominates, and **astra** for
coupled design decisions with serious consequences or weak verification.
Record the concrete reason in each L1. The scores inform judgment.

## Validate the selection

Store the class, effort, rationale, ordered allowed fallback classes (or
`none`) and an observable escalation trigger. The supervisor dispatches the
authored choice. Within user constraints it may revise the policy with a
recorded reason when the evidence changes. At each launch or safe resume,
resolve the class to the highest numeric release of that class in the owning
runtime catalog. Validate effort on that release. A missing class or unsupported
effort requires an explicit policy decision. For legacy exact IDs, preserve
the exact selection.

Validate availability and effort support against the actual runtime catalog's
exact IDs and supported efforts. Configured mode does not require a server-issued
catalog revision or a child receipt. For an existing selected v1 policy, call
`gestalt_org_plan_health` once and use `executorLaunch`: `validated:true` with
`code:CATALOG_MATCH` validates its requested model/effort against the owning
runtime's `model/list` response before a child exists. Check its L1 and requested class against the plan. Pass the returned
`resolvedModel` as the actual model ID. Mobile revalidates at dispatch; this read is
not enduring launch authority. Preserve Manual Off and all review/evidence gates.

The separate `modelPolicy.catalogRevision` is child-only evidence; null before
launch does not establish catalog unavailability and is not a prelaunch blocker.
`CHILD_NOT_LAUNCHED`, unknown child settings and `attested:false` are expected
before launch. Do not rerun new-model selection or declare attention merely
because there is no child. If `executorLaunch` is missing, identify an older
health bridge rather than claiming the runtime catalog itself is absent.

`executorLaunch.catalog.fingerprint` is a local digest of normalized runtime
catalog content, with its source and observation time. It is not a server-issued
revision or settings attestation. An actual `CATALOG_UNAVAILABLE`,
`MODEL_UNAVAILABLE` or `EFFORT_UNSUPPORTED` from this read remains a concrete
capability failure, not grounds for a silent substitution or repeated approval.

For authoring/new selection, the pure contract in
`../scripts/org-plan-model-policy.mjs` consumes a normalized snapshot
`{source: "runtime", revision, models: [{id, reasoningEfforts}]}`. The caller
must obtain that snapshot from the runtime catalog and retain its
provenance; a fixture, guessed list, tool-schema suggestion or profile default
is not live availability evidence. Here `revision` may identify the normalized
content digest; a runtime-issued revision is not a configured-mode prerequisite.
Missing actual catalog content stays unknown to this selector; do not confuse it
with missing child evidence. No model probe turns or live setup mutations are needed.

When the preferred model is unavailable, only an explicitly allowed, available
fallback may be used, with a recorded
reason. All fallback IDs must satisfy the user's ceiling; an unavailable unused
fallback remains unavailable, never a promise. If the runtime lacks the
requested effort, stop rather than silently raising effort. A task legitimately
rescored after investigation requires a new rationale and validation.

## Effort choices

The author may choose any reasoning effort supported for the selected model
by the runtime. Record the rationale and revalidate the pair when it changes.
No separate exception packet or repeated human approval is required just to
select high or another supported effort. Existing detailed necessity packets
remain optional; if supplied, retain their complete fields under the schema.
Rubric scores, retry counts and setup defaults never make the choice for the
author. Preserve one writer, explicit user limits and all verification gates.
