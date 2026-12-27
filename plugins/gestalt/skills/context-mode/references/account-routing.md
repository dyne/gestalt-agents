# Account routing

## Establish authority

Before a GitHub read, write, listener or evidence fetch, establish from trusted
host/session state whether the workspace uses managed GitHub scope or legacy
login. Codex principal, GitHub actor, resource owner, Git author/committer and
signing key are independent. A connected app, matching label, model-supplied
account/repository ID or successful login proves no binding. Unknown workspace
authority means stop all remote operations and report the missing evidence.

In managed mode use the GitHub app only when the host verifies its connector,
actor, resource owner, repository subset and requested capability against the
current workspace selection and epoch. With a known managed binding but an
unverifiable or mismatched app, skip that app; use an independently authorized
scoped host operation such as `gestalt_github_operation` if available. An
unsupported capability alone may use another independently authorized scoped
operation; it grants no extra permission. An actual authorization denial means
stop the affected operation; never try an alternate route. Inspect the live
schema; submit constrained operation inputs, never credentials, selectors or
invented authority proofs. The host resolves selection and checks each call,
including descendants and resumed sessions. Writes require fresh host
confirmation in addition to the user's task authorization. Missing broker,
disabled host, revoked/stale binding or denial means stop; never fall back to
ambient `gh`, another connector/account, raw HTTP or an environment token.

In explicitly established legacy mode, try the connected GitHub app first
within the user's authorization. Use existing `gh` authentication for event
listening or capabilities the app lacks. Legacy login does not authorize an
account change or turn a managed workspace into legacy mode. Never solicit,
read, paste, export or log credentials; direct setup/replacement to trusted host
controls. Do not run `gh auth login` or swap global authentication to fix a task.

## Listeners, evidence and capability limits

`gh` listeners, watchers and `ctx_test_evidence` GitHub mode use ambient CLI
authentication; being read-only does not make them compatible. A denial stops
the affected operation without another transport or identity. In managed mode
use them only if the host explicitly verifies an equivalent scoped transport
for that operation and its lifetime. Otherwise use authorized scoped status/log
operations, save bounded non-secret captures and analyze them as local evidence;
if those operations are unavailable, report verification as unverified. Keep
repository, candidate SHA, run/attempt/job identities, original observation time
and complete failure coverage. Invalidate affected evidence on binding changes;
reconcile in-flight writes with the original request reference before retrying.
Never retry an uncertain outcome with a new reference to obtain another write.

A fine-grained PAT may lack Checks API support. Do not request unsupported
Checks permissions or infer them from Actions access. Use authorized Actions
status, or a separately authorized compatible App when documented and proven;
otherwise report the capability unavailable. Pending organization approval,
owner/repository restrictions, branch rules and actor rights still apply. Never
silently add Administration or broaden scopes to repair an access failure.

## Commits and signing

Review acceptance authorizes only the prescribed local commit. Push, PR, CI and
deployment still need their own permission. For an authorized commit use
`gestalt_git_commit` with the reviewed repository and message when available.
Its host-configured public author/committer identity and signing policy are
independent of GitHub selection and Codex login. Inspect the returned commit
object and required signature; never reconstruct it through a GitHub API.
An authorized local host commit may proceed offline or with unknown GitHub
workspace authority when its own review, local identity and signing checks pass.
Unknown GitHub authority stops remote operations, not this local host path.

If the tool is absent or returns `NOT_CONFIGURED`, ordinary Git with inherited
settings is allowed only in established legacy mode or when the host explicitly
permits that local fallback under the same identity and signing policy. In
managed mode an unavailable required host commit path means stop. Signing
failure always means stop: preserve the error and staged work, report bounded
non-secret diagnostics, and route repair to trusted host controls. Never disable
signing, change the author/key, extract a private key or substitute an unsigned
commit. After separate push authorization, publish the exact commit object to
preserve identity and signature. Org Plan review, staged-path exclusions and
one-commit gates remain mandatory.

## Troubleshooting

Report the bounded error code, operation, public actor/resource/repository
identity when available and missing verification; never token values or secret
store paths. Refresh trusted status after selection/revocation changes. A
missing broker, unsupported capability or denied call is not permission to
install, reconfigure or bypass enforcement. Old plugins and this guidance do
not replace mandatory host enforcement.
