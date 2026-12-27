# Visual evidence handoff (version 1)

Load when preparing or evaluating a visual matrix, screenshot preview or crop.
Use the existing milestone writer for first-pass inspection. A separately
authorized reviewer applies only where the plan calls for one. The root keeps
independent acceptance and may disagree, inspect the same evidence or request
the smallest required original region. Delegation changes no review authority.

## Evidence and coverage

Retain an authorized, retrievable original. Bind each case to the exact
candidate SHA and dirty-input digest, run and attempt, original artifact digest,
actual pixel dimensions, viewport and scale. Distinguish a synthetic scale label
from observed native Windows version, interactive desktop, effective DPI and
viewport. A synthetic image cannot qualify native rendering.

Bind each preview to its own digest, parent digest, crop coordinates
`[x,y,width,height]` in original pixels, actual dimensions and covered assertion
IDs. Verify both digests, bounds and crop pixels against the retained parent.
Coverage requires the entire assertion region; a partial crop is uncovered.
An omitted region is unresolved even on a clean control. A green visible panel
cannot establish the color of a badge outside the preview.

Record `pass`, `defect` or `unresolved` for every required assertion. Retrieve
the original or an exact parent region for an uncovered or ambiguous assertion,
subtle rendering, critical regression, or explicit original-view requirement.
If ambiguity remains, keep unresolved and obtain further evidence. Wrong
candidate/run/attempt, stale parent, digest mismatch, missing original or denied
access cannot satisfy a gate. Never infer pass from missing evidence.

## Bounded reports and reuse

A case report carries version, candidate, run, attempt, opaque case ID,
viewport, scale label or observed scale, assertion, viewed artifact digest,
parent digest, view kind, preview coverage and result. Keep the entire goal
handoff within **2048 UTF-8 bytes**, including labels and references, using the
evidence contract's digest-bound manifest and overflow fields. The manifest
retains all case reports, original/preview access references, dimensions, bounds,
coverage, uncertainties and failures. Reauthorize retrieval in the receiving
context; a path or digest grants no access. Keep image bytes out of reports.

Reuse only identical evidence and assertions with unchanged candidate, run,
attempt, artifact bytes, crop, viewport/scale, coverage, access and provenance.
Retain the original observation time. A changed assertion invalidates that
assertion's result; unrelated identical evidence may remain reusable. Revalidate
source availability and digests before reuse. Reuse never grants acceptance.
When assertion criteria change, supply the independently frozen phase requirements
to scoring (`score --requirements PATH`). The requirements bind expected revision
and original-view requirements; changing only a report's revision label cannot
qualify a preview. Versioned phase reports without frozen requirements remain
unresolved. Both qualification and observer retrieval check artifact
confinement before opening bytes.

## Reproducible qualification

From the repository root:

```sh
python3 tests/plugins/gestalt/visual-evidence.py generate /authorized/task/visual-v1
python3 tests/plugins/gestalt/visual-evidence.py score /authorized/task/visual-v1 /authorized/task/reports.json
bash tests/plugins/gestalt/test-evidence-contract.sh
bash tests/plugins/gestalt/test-instruction-contract.sh
```

Generation emits 24 opaque, deterministically shuffled cases: four installer
states at two actual viewports (1366×768 and 1920×1080), each labeled 100%, 150%
and 200%. Each has progress, caption and badge assertions. The preview recipe is
`[38,76,440,156]` within a 640×360 panel, scaled to actual viewport dimensions.
Every badge is omitted. `manifest.json` binds original/preview PNGs and coverage;
`expected-results.json` is a **separate scoring key**, digest-bound to that
manifest. Keep the key and pixel oracle out of trial contexts until scoring.
The committed `tests/plugins/gestalt/fixtures/visual-evidence-v1-*.json` files
pin the default manifest and separate key for compatibility; regenerate their
referenced PNGs into the authorized task directory before inspection.
Defaults identify a synthetic fixture candidate. For a matched source trial,
pass `--candidate-sha SHA --diff-digest DIGEST --run RUN` from verified host
evidence; do not treat the synthetic defaults as an actual checkout identity.
The scorer compares actor observations after provenance/coverage qualification;
it performs no model perception. Report missing assertions, duplicate reports,
missed defects, false alarms and escalations separately. Score one settled
report per case/assertion; retain intermediate escalations in the trial audit.
Correct scores alone
do not establish model accuracy, token savings or native Windows qualification.

Repository tests require only Python's standard library and synthetic data.
The optional `validate-pilot /authorized/pilot` command verifies the four
historical preview tiles and case D pixel-for-pixel at handoff; repository gates
never require that private workspace. A matched live trial, fresh contexts and
provider usage measurement are separate from this qualification contract.
For that trial, load the [candidate-matched comparison](visual-comparison.md).
