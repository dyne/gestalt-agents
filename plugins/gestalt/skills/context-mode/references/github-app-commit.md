# Create the original commit through the GitHub app

Apply [account routing](account-routing.md#github-publication) first. Use the
connected Codex GitHub app. Never request a token or run a second agent to
perform an authenticated write.

## Before uploading anything

1. Confirm publication authority for the exact owner, repository and branch.
   Verify the app actor and repository access. Check the live tools for blob,
   tree, commit, branch creation or conditional ref update and reads. Respect
   branch policy, identity, signing, review and hook requirements. Use native
   Git for local-only work and required local commits. Stop on denial.
2. Stage only reviewed paths. Inspect `git diff --cached` and check for secrets.
   Never send unreviewed content or excluded plan files. Existing local-only
   commits normally need exact Git transport. If GitHub already has the desired commit,
   use its SHA directly. Never flatten a local series into a new commit.
3. For an existing target, read its current head through the app. For a new
   branch verify absence and read the authorized base branch tip instead.
   That SHA must equal local HEAD. Work on the corresponding local topic
   branch. Stop on drift or a detached HEAD. Do not write to the base branch.
4. From the repository root run `node HELPER prepare PARENT` with the installed
   [helper](../scripts/github-index.mjs) path and the verified full SHA. Keep
   its parsed JSON as `plan`. Check the listed paths, modes, deletions and local
   ref against the review. The helper uses the Git index, including partial
   staging. It creates no commit.

## Create once

Use the following sequence in the tool orchestration runtime. Resolve each
operation against the live connector. Bind `github` to a call returning the
successful structured result or throwing on error. Bind `local` to the native
helper with separate argv, returning exact stdout only on exit zero. Never
interpolate paths or messages into shell source. Keep base64 inside the tool
runtime. Do not print file data. Reject truncated output. Recheck the reviewed
snapshot before creating the commit.

```js
async function createOriginal({ github, local, plan, repository, message }) {
  const { parent, tree_sha, base_tree_sha, tree_elements } = plan;
  const call = (operation, args) => github(operation, { repository_full_name: repository, ...args });
  const check = (ok) => { if (!ok) throw Error('GitHub commit input or result changed'); };
  const verify = async () => {
    const current = JSON.parse(await local('prepare', parent));
    check(current.ref === plan.ref && current.tree_sha === tree_sha &&
      current.base_tree_sha === base_tree_sha &&
      JSON.stringify(current.tree_elements) === JSON.stringify(tree_elements));
  };
  await verify();
  for (const sha of new Set(tree_elements.map(e => e.sha).filter(Boolean))) {
    const content = await local('blob', parent, tree_sha, sha);
    const blob = await call('create_blob', { content, encoding: 'base64' });
    check(blob.sha === sha);
  }
  const tree = await call('create_tree', { base_tree_sha, tree_elements });
  check(tree.sha === tree_sha);
  await verify();
  const commit = await call('create_commit', { parent_sha: parent, tree_sha, message });
  check(/^[0-9a-f]{40}$/.test(commit.sha));
  return commit.sha;
}
```

Record the returned SHA immediately. Verify its parent, tree and message
through available GitHub reads or by fetching that object. If a read omits
the tree, the matched create-tree receipt and exact create-commit request
bind the tree. Recheck the target before publication. For a still absent new
branch use `create_branch` with that SHA. For an existing branch use
`update_ref` with `expected_sha` equal to the original parent and `force: false`.
Never force, retry a failed lease or create a substitute commit. On any
uncertain result stop and reconcile through reads using the original receipt.
If the branch moved, preserve the original SHA and report the conflict.

## Synchronize the checkout

Read the branch back and require the exact returned SHA. Fetch the branch
through authorized read-only Git transport without changing local HEAD.
Verify the fetched SHA, then run
`node HELPER adopt PARENT TREE_SHA COMMIT_SHA LOCAL_REF` with the plan's
parent, staged tree, returned commit and original full local ref. This checks
the index, single parent and tree before advancing the named branch only
if its tip still matches the parent. Verify HEAD and report the commit link.
Continue with the authorized PR using that same branch.

If fetch or adoption fails, report the published SHA and pending local sync.
Leave staged work intact. Never run a second commit, reset, amend or force
push to reconcile. Resume at the failed read or adoption step after repair.

## Approved replacement

Only after the [existing commit exception](account-routing.md#existing-commit-exception)
has been authorized, use a separate temporary topic branch and clean linked
worktree at the verified destination base. Keep the original branch, index
and working files intact. Check a linear chain from that base and review each
original diff and message for publication. Stop on merges, unrelated changes,
excluded files or a changed destination.

For each approved full SHA, in order, load its exact tree into the temporary
index with `git read-tree ORIGINAL_SHA`. Verify `git write-tree` equals
`ORIGINAL_SHA^{tree}`. Run the prepare and create sequence above against the
current temporary tip using the original message. Verify the app commit,
record both IDs and fetch and adopt the replacement only on the temporary
branch before continuing. Where authorized reads cannot fetch intermediate
objects, use the app's verified previous tree and replacement parent SHA
to create the next commit from the reviewed original tree delta. Never guess
an object or recreate an uncertain write. Recheck the original destination
lease and publish only the final verified tip. Preserve the original local
branch even after success.
