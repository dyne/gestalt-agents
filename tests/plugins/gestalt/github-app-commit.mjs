import assert from 'node:assert/strict';
import test from 'node:test';
import { execFileSync } from 'node:child_process';
import { chmodSync, mkdtempSync, rmSync, writeFileSync, readFileSync, unlinkSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { runInNewContext } from 'node:vm';

const skill = resolve(import.meta.dirname, '../../../plugins/gestalt/skills/context-mode');
const doc = readFileSync(join(skill, 'references/github-app-commit.md'), 'utf8');
const recipe = doc.split('```js\n')[1].split('\n```')[0];
const createOriginal = runInNewContext(recipe + '\ncreateOriginal');

function fixture(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'app-commit-'));
  t.after(() => rmSync(cwd, { force: true, recursive: true }));
  const env = { ...process.env, GIT_CONFIG_GLOBAL: join(cwd, 'empty'), GIT_CONFIG_NOSYSTEM: '1' };
  const exec = (command, args, input) => execFileSync(command, args, {
    cwd, env, input, stdio: 'pipe', encoding: 'utf8',
  }).trimEnd();
  const git = (...args) => exec('git', args);
  const local = (...args) => exec(process.execPath, [join(skill, 'scripts/github-index.mjs'), ...args]);
  const write = (file, data) => writeFileSync(join(cwd, file), data);
  git('init', '-b', 'topic');
  git('config', 'user.name', 'Test');
  git('config', 'user.email', 'test@example.invalid');
  write('remove me', 'old');
  write('partial', 'original');
  git('add', '.');
  git('commit', '-m', 'base');
  const parent = git('rev-parse', 'HEAD');
  unlinkSync(join(cwd, 'remove me'));
  write('partial', 'reviewed');
  write('binary', Buffer.from([255, 0, 1]));
  git('add', '-A');
  git('update-index', '--chmod=+x', 'binary');
  write('partial', 'unstaged');
  const plan = JSON.parse(local('prepare', parent));
  const calls = [];
  const github = (operation, args) => {
    calls.push(operation);
    assert.equal(args.repository_full_name, 'owner/project');
    if (operation === 'create_blob') {
      assert.equal(args.encoding, 'base64');
      return { sha: exec('git', ['hash-object', '--stdin'], Buffer.from(args.content, 'base64')) };
    }
    if (operation === 'create_tree') {
      assert.equal(args.base_tree_sha, git('rev-parse', 'HEAD^{tree}'));
      assert.deepEqual(args.tree_elements, [
        { path: 'binary', mode: '100755', type: 'blob', sha: git('rev-parse', ':binary') },
        { path: 'partial', mode: '100644', type: 'blob', sha: git('rev-parse', ':partial') },
        { path: 'remove me', mode: '100644', type: 'blob', sha: null },
      ]);
      return { sha: git('write-tree') };
    }
    assert.equal(operation, 'create_commit');
    assert.equal(args.parent_sha, parent);
    assert.equal(args.tree_sha, plan.tree_sha);
    // Stand in for a fetched app object without advancing local HEAD.
    return { sha: git('commit-tree', args.tree_sha, '-p', parent, '-m', args.message) };
  };
  const create = (override = github) => createOriginal({
    github: override, local, plan, repository: 'owner/project', message: 'one commit',
  });
  const adopt = sha => local('adopt', parent, plan.tree_sha, sha, plan.ref);
  return { git, local, write, plan, parent, github, calls, create, adopt };
}

test('the app creates one commit from reviewed blobs and adoption preserves unstaged edits', async t => {
  const { git, parent, calls, create, adopt } = fixture(t);
  const sha = await create();
  assert.deepEqual(calls, ['create_blob', 'create_blob', 'create_tree', 'create_commit']);
  assert.equal(git('rev-parse', 'HEAD'), parent);
  assert.equal(adopt(sha), sha);
  assert.equal(git('rev-parse', 'HEAD'), sha);
  assert.equal(git('show', 'HEAD:partial'), 'reviewed');
  assert.match(git('diff'), /\+unstaged/);
  assert.equal(git('diff', '--cached'), '');
  assert.throws(() => adopt(sha));
});

test('rejects local-only ancestors, signing, hooks and blobs outside the review', t => {
  const { local, git, parent, plan, write } = fixture(t);
  assert.throws(() => local('prepare', 'f'.repeat(40)), /Remote parent/);
  assert.throws(() => local('blob', parent, plan.tree_sha, git('rev-parse', 'HEAD:partial')), /outside/);
  git('config', 'commit.gpgSign', 'true');
  assert.throws(() => local('prepare', parent), /signing/);
  git('config', 'commit.gpgSign', 'false');
  write('.git/hooks/pre-commit', 'exit 1');
  git('config', 'core.hooksPath', '.git/hooks');
  if (process.platform !== 'win32') {
    chmodSync(join(git('rev-parse', '--show-toplevel'), '.git/hooks/pre-commit'), 0o755);
    assert.throws(() => local('prepare', parent), /hook/);
  }
});

test('changed tree or index blocks commit creation', async t => {
  const { github, git, calls, create } = fixture(t);
  await assert.rejects(create((op, args) => op === 'create_tree' ? { sha: 'wrong' } : github(op, args)), /changed/);
  await assert.rejects(create((op, args) => {
    const result = github(op, args);
    if (op === 'create_tree') git('add', 'partial');
    return result;
  }), /changed/);
  assert.ok(!calls.includes('create_commit'));
});

test('a failed app commit is never replayed locally', async t => {
  const { github, calls, git, parent, create } = fixture(t);
  await assert.rejects(create((op, args) => {
    const result = github(op, args);
    if (op === 'create_commit') throw Error('lost receipt');
    return result;
  }), /lost receipt/);
  assert.equal(calls.filter(c => c === 'create_commit').length, 1);
  assert.equal(git('rev-parse', 'HEAD'), parent);
});

test('rejects wrong fetched commit, changed branch and new staged changes', async t => {
  const { git, parent, adopt, create } = fixture(t);
  const sha = await create();
  assert.throws(() => adopt(parent), /unexpected tree or parents/);
  git('switch', '-c', 'other');
  assert.throws(() => adopt(sha), /Check branch/);
  git('switch', 'topic');
  git('add', 'partial');
  assert.throws(() => adopt(sha), /Staged tree changed/);
  assert.equal(git('rev-parse', 'HEAD'), parent);
});

test('approved replacement can use the exact original tree while preserving the original ref', async t => {
  const { git, plan, parent, create, adopt } = fixture(t);
  const original = git('commit-tree', plan.tree_sha, '-p', parent, '-m', 'one commit');
  git('branch', 'original', original);
  git('config', 'user.name', 'App attribution');
  git('read-tree', original);
  const replacement = await create();
  assert.notEqual(replacement, original);
  assert.equal(git('rev-parse', replacement + '^{tree}'), git('rev-parse', original + '^{tree}'));
  assert.equal(adopt(replacement), replacement);
  assert.equal(git('rev-parse', 'original'), original);
  assert.match(git('diff'), /\+unstaged/);
});
