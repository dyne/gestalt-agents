// Local half of the GitHub app workflow. No credentials, network or commit creation.
import { execFileSync } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';

function check(value, reason) {
  if (!value) throw new Error(reason);
}

function git(args, input) {
  return execFileSync('git', ['--no-replace-objects', ...args], {
    input, stdio: ['pipe', 'pipe', 'pipe'], maxBuffer: 8 * 1024 * 1024,
  });
}
const line = (...args) => git(args).toString().trimEnd();
const oid = value => /^[0-9a-f]{40}$/.test(value);
const gitPath = name => line('rev-parse', '--git-path', name);

function snapshot(parent) {
  check(oid(parent) && line('rev-parse', 'HEAD') === parent, 'Remote parent must match local HEAD');
  check(!line('rev-parse', '--show-prefix'), 'Run from the repository root');
  const ref = line('symbolic-ref', 'HEAD');
  check(ref.startsWith('refs/heads/'), 'Select a local branch');
  for (const state of ['MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-apply', 'rebase-merge', 'sequencer']) {
    check(!existsSync(gitPath(state)), 'Finish the existing Git operation first');
  }
  check(line('config', '--type=bool', '--default=false', '--get', 'commit.gpgSign') === 'false',
    'Local signing required');
  for (const name of ['pre-commit', 'prepare-commit-msg', 'commit-msg', 'post-commit', 'pre-push']) {
    const hook = statSync(gitPath('hooks/' + name), { throwIfNoEntry: false });
    check(!hook || !(hook.mode & 0o111), 'Local Git hook requires native Git');
  }
  const tree = line('write-tree');
  const base = line('rev-parse', parent + '^{tree}');
  check(tree !== base, 'No staged changes');
  const raw = git(['diff-tree', '-r', '-z', '--raw', '--no-abbrev', '--no-renames', base, tree]);
  const fields = new TextDecoder('utf-8', { fatal: true }).decode(raw).split('\0');
  const entries = [];
  for (let i = 0; i < fields.length - 1; i += 2) {
    const [old, mode, , sha, change] = fields[i].split(' ');
    const path = fields[i + 1];
    check(!/[\p{Cc}]/u.test(path) && !path.includes('\\'), 'Unsupported GitHub path');
    check(mode !== '160000' && old !== ':160000', 'Submodule change requires native Git');
    check(['A', 'D', 'M', 'T'].includes(change) && oid(sha), 'Unsupported staged change');
    entries.push({ path, mode: change === 'D' ? old.slice(1) : mode, type: 'blob',
      sha: change === 'D' ? null : sha });
  }
  return { ref, parent, base_tree_sha: base, tree_sha: tree, tree_elements: entries };
}

function main([command, parent, expected, target, ref, ...extra]) {
  const snapshotNow = snapshot(parent);
  const { tree_sha: tree, tree_elements: entries } = snapshotNow;
  check(!extra.length, 'Unexpected arguments');
  if (command === 'prepare' && expected === undefined) {
    return JSON.stringify(snapshotNow);
  }
  check(expected === tree, 'Staged tree changed');
  if (command === 'blob' && ref === undefined) {
    check(oid(target) && entries.some(e => e.sha === target), 'Blob outside staged changes');
    return git(['cat-file', 'blob', target]).toString('base64');
  }
  check(command === 'adopt' && ref === snapshotNow.ref && oid(target), 'Check branch and commit');
  check(line('cat-file', '-t', target) === 'commit', 'Expected a fetched commit');
  check(line('show', '-s', '--format=%T %P', target) === tree + ' ' + parent,
    'Fetched commit has unexpected tree or parents');
  // Address the reviewed branch directly so a checkout cannot redirect the update.
  // Compare-and-swap its tip without touching the index or working files.
  git(['update-ref', '--no-deref', '-m', 'adopt GitHub app commit', ref, target, parent]);
  return target;
}

try {
  process.stdout.write(main(process.argv.slice(2)));
} catch (error) {
  console.error(error.status !== undefined ? 'Git operation failed. Inspect the branch and index.' : error.message);
  process.exitCode = 1;
}
