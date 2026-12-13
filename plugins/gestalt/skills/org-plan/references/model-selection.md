# Org Plan model selection

## Select role settings

For a new plan, run `org-plan role-settings`. Use the returned executor pair in
each L1 drawer and the terminalReview pair in the document header. Record any
user-requested overrides there. The [schema](model-policy-schema.md) defines the fields.

Before spawning, run `org-plan role-settings PLAN L1_ID` or
`org-plan role-settings PLAN --terminal`. Each returns the plan's explicit pair,
otherwise that role's setting from `$GESTALT_HOME/org-plan-models.json`
(default directory `~/.gestalt`), otherwise `sol` / `medium`. Exact model IDs
stay exact. Resolve a class to its newest release in the owning runtime catalog.
Pass the resolved model and thinking depth explicitly to the fresh default
agent. Preserve the same writer and selection across its L2s and corrections.

## Validate the selection

Check the selected model supports the requested effort before dispatch.
In the standalone CLI, use `codex debug models` to check the model slug and
supported reasoning levels. On Mobile, for v1 L1s, `gestalt_org_plan_health` → `executorLaunch` → `validated:true`
and `CATALOG_MATCH` identifies the resolved model. Configured mode does not
require a server-issued catalog revision or a child receipt.
`modelPolicy.catalogRevision` is child-only evidence; null before launch is
not a prelaunch blocker. The catalog fingerprint is a local digest, not a
server-issued revision. Report CATALOG_UNAVAILABLE, MODEL_UNAVAILABLE or
EFFORT_UNSUPPORTED; never silently substitute another pair.
Preserve Manual Off and all review/evidence gates.
