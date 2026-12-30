# Test targets

## Choosing a method

Test matching targets on the host by default (Linux, Windows or macOS).
For remaining targets without instructions, ask once which method to use
for each: cross-compile only, test on an authorized native machine via SSH
or equivalent, or use GitHub Actions. Record and reuse choices across resumes.
Cross-compilation cannot satisfy a runtime test. If a method is unavailable
or insufficient, ask for another. Never switch to CI automatically.

## GitHub Actions

Apply [account routing](../../context-mode/references/account-routing.md) before
every remote action below, including `gh` watchers, evidence and leased updates.
Standing CI permission never proves connector or credential compatibility.
Unavailable compatible transport leaves the target unverified; stop that remote
action without changing accounts or bypassing a denial.

Reuse standing verification permission without asking again within its scope.
Match Mobile health `continuity.githubVerification` to this plan, GitHub.com
repository and exact branch. For new standing permission, offer the user
`/ci allow OWNER/REPO verify/NAME` in permission-request guidance (or
`/ci revoke OWNER/REPO verify/NAME`). Scope covers verification pushes,
leased refreshes and a draft PR only. Check workflows and reuse matching runs.
If needed, publish one isolated verification branch per plan and a draft PR.
Use a temporary index, leaving the implementation branch untouched. Exclude
plans, secrets and unrelated changes. Prefer fast-forward updates. Rewrite
only an owned verification ref. Pass the last published SHA as `expected_sha`
to the GitHub app’s `update_ref` with `force=true`. If unavailable, use
`--force-with-lease=refs/heads/<ref>:<expected-sha>`. If the lease fails, stop
and inspect the divergence.

Match the head SHA, tested tree, run attempt and required platform jobs to
the candidate. Missing, cancelled or skipped jobs remain unverified.
Follow the [evidence contract](evidence-report.md).

With a fine-grained PAT, use [Actions job results, logs and artifacts](../../context-mode/references/account-routing.md#github-cli-with-a-fine-grained-personal-access-token)
instead of Checks-dependent watchers. Recheck the exact run on completion.
For an approved GitHub.com PR with Checks access, run one foreground [watcher](../assets/watch-pr.mjs)
from the skill directory with all required check names:

```sh
node assets/watch-pr.mjs PR_URL HEAD_SHA "Windows" "macOS"
```

Wait on that process. Inspect failures or changed heads immediately. If events
are unsupported, use `gh pr checks PR_URL --watch --interval 30 --fail-fast`.
Timeout or ambiguous job names require reconciliation, never inferred success.
