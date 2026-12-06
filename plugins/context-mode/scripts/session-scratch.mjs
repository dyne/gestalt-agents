/** Validated v1/v2 consumer with delegated execution-borrower publication. */
import { createHash, randomUUID } from "node:crypto";
import { constants, closeSync, fstatSync, fsyncSync, lstatSync, mkdirSync, mkdtempSync, openSync, readFileSync, readdirSync, realpathSync, renameSync, rmdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, isAbsolute, join, parse, resolve, sep } from "node:path";

export const SESSION_TMP_CONTEXT = "GESTALT_SESSION_TMP_CONTEXT";
// Canonical generated SessionStart/subagent reminder; keep this conditional
// so standalone/operator temporary roots retain their documented behavior.
export const SESSION_SCRATCH_GUIDANCE = "Write deliverables and PoCs in the durable workspace. Verify their files and symlink targets survive removal of scratch and /tmp. Use `context-mode task-dir` under workspace tmp/ for temporary checkouts (standalone: pass absolute workspace). Inherit TMPDIR/TMP/TEMP for disposable runtime data. Remove spent task files after last use, preserve undelivered work durably, and retain the owner until Forget.";
const validId = value => typeof value === "string" && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,255}$/.test(value);
const uuid = value => typeof value === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(value);
const timestamp = value => typeof value === "string" && Number.isFinite(Date.parse(value));
const assert = condition => { if (!condition) throw new Error("invalid context"); };
const ownUid = info => !process.getuid || info.uid === process.getuid();

function canonical(directory) {
  assert(typeof directory === "string" && isAbsolute(directory) &&
    !/[\x00-\x1f\x7f]/.test(directory) && resolve(directory) === directory);
  let current = parse(directory).root;
  for (const part of directory.slice(current.length).split(sep).filter(Boolean)) {
    current = join(current, part);
    const info = lstatSync(current);
    assert(info.isDirectory() && !info.isSymbolicLink());
  }
  assert(realpathSync(directory) === directory);
}

function privateDirectory(directory) {
  canonical(directory);
  const info = lstatSync(directory);
  assert(ownUid(info) && (process.platform === "win32" || (info.mode & 0o777) === 0o700));
}

function jsonRecord(file) {
  // O_NOFOLLOW and a single hard link prevent marker/lease aliases.
  const fd = openSync(file, constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0));
  try {
    const info = fstatSync(fd);
    assert(!lstatSync(file).isSymbolicLink() && info.isFile() && info.nlink === 1 &&
      info.size <= 16384 && ownUid(info) &&
      (process.platform === "win32" || (info.mode & 0o077) === 0));
    return JSON.parse(readFileSync(fd, "utf8"));
  } finally { closeSync(fd); }
}

function runtimeContainer() {
  assert(typeof process.getuid === "function");
  return join(realpathSync("/tmp"), `gs-${process.getuid()}`);
}

/** V2 payload roots are short physical allocations bound to durable ownership. */
function validateRuntime(context, marker) {
  assert(process.getuid && context.runtime &&
    JSON.stringify(context.runtime) === JSON.stringify(marker.runtime));
  const runtime = context.runtime;
  const container = runtimeContainer();
  assert(typeof runtime.directory === "string" && dirname(runtime.directory) === container &&
    /^[0-9a-f]{20}$/.test(runtime.directory.slice(container.length + 1)) &&
    Buffer.byteLength(runtime.directory) <= 48 &&
    typeof runtime.token === "string" && /^[0-9a-f]{64}$/.test(runtime.token) &&
    typeof runtime.identity === "string" && /^\d+:\d+:\d+$/.test(runtime.identity) &&
    runtime.retiring === undefined);
  privateDirectory(container);
  privateDirectory(runtime.directory);
  assert(identity(runtime.directory) === runtime.identity);
  const actual = jsonRecord(join(runtime.directory, ".gestalt-runtime.json"));
  assert(JSON.stringify(actual) === JSON.stringify({
    schemaVersion: 2, ownerId: marker.ownerId, workspacePath: marker.workspacePath,
    token: runtime.token, identity: runtime.identity,
  }));
}

function ownerContext(directory, workspacePath, ownerId) {
  const markerPath = join(directory, ".gestalt-owner.json");
  const marker = jsonRecord(markerPath);
  return { schemaVersion: marker.schemaVersion, workspacePath, ownerId, directory, markerPath,
    ...(marker.schemaVersion === 2 ? { runtime: marker.runtime } : {}) };
}

/** Share Mobile/Launcher's publication fence; never recover it by age or PID. */
function withWorkspacePublication(workspace, operation) {
  canonical(workspace);
  const path = join(workspace, ".gestalt-scratch-lock");
  let claimed = false;
  for (let attempt = 0; attempt < 100; attempt++) {
    try { mkdirSync(path, { mode: 0o700 }); claimed = true; break; }
    catch (error) {
      if (error.code !== "EEXIST") throw error;
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 10);
    }
  }
  assert(claimed);
  privateDirectory(path);
  const fd = openSync(path, constants.O_RDONLY | constants.O_DIRECTORY | constants.O_NOFOLLOW);
  const held = fstatSync(fd, { bigint: true });
  try { return operation(); }
  finally {
    try {
      const current = lstatSync(path, { bigint: true });
      assert(current.isDirectory() && !current.isSymbolicLink() &&
        current.dev === held.dev && current.ino === held.ino && current.birthtimeNs === held.birthtimeNs);
      rmdirSync(path);
    } finally { closeSync(fd); }
  }
}

function checkParentPublications(workspace, logicalParents) {
  const parents = new Set(logicalParents);
  let current = parse(workspace).root;
  for (const part of workspace.slice(current.length).split(sep).filter(Boolean)) {
    current = join(current, part);
    if (part === "tmp") parents.add(dirname(current));
  }
  parents.delete(workspace);
  for (const parent of parents) {
    try { lstatSync(join(parent, ".gestalt-scratch-lock")); }
    catch (error) { if (error.code === "ENOENT") continue; throw error; }
    throw new Error("SESSION_SCRATCH_BUSY");
  }
}

/** An absent context preserves operator fallback; any present invalid value fails. */
function resolveScratchContext(environment, allowReleased = false) {
  if (!Object.hasOwn(environment, SESSION_TMP_CONTEXT)) return null;
  try {
    const context = JSON.parse(environment[SESSION_TMP_CONTEXT]);
    assert([1, 2].includes(context?.schemaVersion) && validId(context.ownerId));
    canonical(context.workspacePath);
    const container = join(context.workspacePath, "tmp", "sessions");
    assert(context.directory === join(container, context.ownerId) &&
      context.markerPath === join(context.directory, ".gestalt-owner.json"));
    // An existing user tmp parent keeps its modes; managed descendants are private.
    canonical(dirname(container));
    assert(ownUid(lstatSync(dirname(container))));
    privateDirectory(container);
    privateDirectory(context.directory);
    const marker = jsonRecord(context.markerPath);
    assert(marker?.schemaVersion === context.schemaVersion && marker.ownerId === context.ownerId &&
      marker.workspacePath === context.workspacePath && validId(marker.sessionId) &&
      timestamp(marker.createdAt) && Array.isArray(marker.providerThreads) &&
      marker.providerThreads.every(thread => ["codex", "kimi"].includes(thread?.provider) && validId(thread.threadId)));
    if (marker.ownerKind === "mobile-session") {
      assert(context.ownerId === "mobile-" + createHash("sha256").update(marker.sessionId).digest("hex") &&
        marker.authority?.kind === "mobile-roster" && marker.authority.sessionId === marker.sessionId);
    } else {
      const prefix = marker.ownerKind === "cli-session" ? "cli-" : marker.ownerKind === "workspace-service" ? "service-" : "";
      assert(prefix && context.ownerId.startsWith(prefix) && uuid(context.ownerId.slice(prefix.length)) &&
        marker.sessionId === context.ownerId && marker.authority?.kind === "lease" && uuid(marker.authority.leaseId));
      const leases = join(context.directory, "leases");
      privateDirectory(leases);
      const lease = jsonRecord(join(leases, marker.authority.leaseId + ".json"));
      assert(lease?.schemaVersion === 1 && lease.ownerId === context.ownerId && lease.workspacePath === context.workspacePath &&
        lease.leaseId === marker.authority.leaseId && (lease.state === "active" || allowReleased && lease.state === "released" && lease.consumers.length === 0) && uuid(lease.processIdentity) &&
        timestamp(lease.createdAt) && timestamp(lease.updatedAt) &&
        Array.isArray(lease.consumers) && lease.consumers.every(validId));
    }
    if (context.schemaVersion === 2) validateRuntime(context, marker);
    else assert(context.runtime === undefined && marker.runtime === undefined);
    return context;
  } catch {
    // Do not expose private workspace paths or attacker-controlled JSON/errors.
    throw new Error("SESSION_SCRATCH_INVALID_CONTEXT: managed temporary context validation failed");
  }
}

export function resolveSessionScratch(environment = process.env) {
  return resolveScratchContext(environment);
}

export function resolveScratchDirectory(fallback = tmpdir) {
  const context = resolveSessionScratch();
  return context ? context.directory : fallback();
}

/** Allocate once per task. The selected workspace stays authoritative across cd and child agents. */
export function createTaskDirectory(workspace, environment = process.env) {
  const context = resolveSessionScratch(environment);
  if (context) {
    if (workspace !== undefined && workspace !== context.workspacePath)
      throw new Error("Task workspace differs from the managed session workspace");
    return withBorrowerFences(context, () => {
      resolveSessionScratch(environment);
      return mkdtempSync(join(context.directory, "task-"));
    });
  }
  if (!workspace || !isAbsolute(workspace))
    throw new Error("Without a managed session, pass the absolute workspace to context-mode task-dir");
  canonical(workspace);
  assert(lstatSync(workspace).isDirectory());
  const root = join(workspace, "tmp");
  return withWorkspacePublication(workspace, () => {
    checkParentPublications(workspace, []);
    try { mkdirSync(root, { mode: 0o700 }); }
    catch (error) { if (error.code !== "EEXIST") throw error; }
    canonical(root);
    const info = lstatSync(root);
    assert(info.isDirectory() && ownUid(info));
    return mkdtempSync(join(root, "task-"));
  });
}

/** Read-only inventory of workspace scratch directories plus this session's bound runtime. */
export function taskUsageDirectories(workspace, environment = process.env) {
  const context = resolveSessionScratch(environment);
  if (context && workspace !== undefined && workspace !== context.workspacePath)
    throw new Error("Task workspace differs from the managed session workspace");
  const selected = workspace ?? context?.workspacePath;
  if (!selected || !isAbsolute(selected)) throw new Error("Pass an absolute workspace to context-mode task-usage");
  canonical(selected);
  const temporary = join(selected, "tmp");
  const directories = [];
  try { canonical(temporary); } catch (error) {
    if (error.code === "ENOENT" && !context) return [];
    throw error;
  }
  assert(ownUid(lstatSync(temporary)));
  for (const entry of readdirSync(temporary, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const path = join(temporary, entry.name);
    if (entry.name !== "sessions") { directories.push(path); continue; }
    privateDirectory(path);
    for (const owner of readdirSync(path, { withFileTypes: true }))
      if (owner.isDirectory()) directories.push(join(path, owner.name));
  }
  if (context?.runtime) directories.push(context.runtime.directory);
  return directories;
}

/** Forward the exact four-variable contract, deriving temp values from ownership. */
export function scratchEnvironment(environment = process.env) {
  const context = resolveSessionScratch(environment);
  const directory = context?.runtime?.directory ?? context?.directory;
  return context ? { ...environment, TMPDIR: directory, TMP: directory, TEMP: directory } : { ...environment };
}

const identity = directory => {
  const info = lstatSync(directory, { bigint: true });
  assert(info.isDirectory() && !info.isSymbolicLink());
  return `${info.dev}:${info.ino}:${info.birthtimeNs}`;
};

function leaseRecords(context) {
  const directory = join(context.directory, "leases");
  privateDirectory(directory);
  return readdirSync(directory).map(name => {
    const value = jsonRecord(join(directory, name));
    assert(uuid(value.leaseId) && name === value.leaseId + ".json" &&
      value.schemaVersion === 1 && value.ownerId === context.ownerId &&
      value.workspacePath === context.workspacePath && uuid(value.processIdentity) &&
      timestamp(value.createdAt) && timestamp(value.updatedAt) &&
      ["active", "released"].includes(value.state) && Array.isArray(value.consumers) &&
      value.consumers.every(validId) && (value.state !== "released" || value.consumers.length === 0));
    return value;
  });
}

/** Same outermost-first containment and owner fences as Mobile/Launcher. */
function withBorrowerFences(context, operation) {
  return withWorkspacePublication(context.workspacePath, () => withContainmentFences(context, operation));
}

function withContainmentFences(context, operation) {
  const ancestors = [], claims = [];
  const runtimeBase = process.getuid ? runtimeContainer() : undefined;
  const visiting = new Set();
  const discover = selected => {
    assert(!visiting.has(selected) && visiting.size < 64);
    visiting.add(selected);
    const parts = selected.slice(parse(selected).root.length).split(sep).filter(Boolean);
    let directory = parse(selected).root;
    for (let index = 0; index < parts.length; index++) {
      directory = join(directory, parts[index]);
      if (runtimeBase && dirname(directory) === runtimeBase) {
        privateDirectory(directory);
        const record = jsonRecord(join(directory, ".gestalt-runtime.json"));
        assert(typeof record.workspacePath === "string" && validId(record.ownerId));
        const locator = ownerContext(join(record.workspacePath, "tmp", "sessions", record.ownerId), record.workspacePath, record.ownerId);
        resolveScratchContext({ [SESSION_TMP_CONTEXT]: JSON.stringify(locator) }, true);
        assert(locator.runtime?.directory === directory);
        discover(locator.directory);
      }
      if (index >= 2 && parts[index - 1] === "sessions" && parts[index - 2] === "tmp") {
        if (ancestors.some(ancestor => ancestor.path === directory)) continue;
        assert(ancestors.length < 64);
        const workspacePath = dirname(dirname(dirname(directory)));
        const locator = ownerContext(directory, workspacePath, parts[index]);
        // Capture the path per ancestor, not the mutable traversal variable.
        const path = directory;
        const provenance = () => {
          resolveScratchContext({ [SESSION_TMP_CONTEXT]: JSON.stringify(locator) }, true);
          const marker = jsonRecord(locator.markerPath);
          if (readdirSync(path).includes("leases")) leaseRecords(locator);
          else assert(marker.ownerKind === "mobile-session");
          return JSON.stringify([identity(path), marker.schemaVersion, marker.ownerKind,
            marker.ownerId, marker.workspacePath, marker.sessionId, marker.createdAt, marker.authority, marker.runtime]);
        };
        ancestors.push({ path, workspacePath, provenance, expected: provenance() });
      }
    }
    visiting.delete(selected);
  };
  discover(context.directory);
  const logicalParents = ancestors.map(ancestor => ancestor.workspacePath);
  checkParentPublications(context.workspacePath, logicalParents);
  const claim = path => {
    mkdirSync(path, { mode: 0o700 });
    const expected = identity(path);
    const held = { path, expected, fd: undefined };
    claims.push(held);
    privateDirectory(path);
    held.fd = openSync(path, constants.O_RDONLY | constants.O_DIRECTORY | constants.O_NOFOLLOW);
    const info = fstatSync(held.fd, { bigint: true });
    assert(expected === `${info.dev}:${info.ino}:${info.birthtimeNs}`);
  };
  try {
    for (const ancestor of ancestors) {
      claim(join(ancestor.path, ".containment-lock"));
      assert(ancestor.expected === ancestor.provenance());
    }
    const marker = jsonRecord(context.markerPath);
    claim(join(context.directory, marker.ownerKind === "mobile-session" ? ".controller-lock" : ".association-lock"));
    resolveScratchContext({ [SESSION_TMP_CONTEXT]: JSON.stringify(context) }, true);
    for (const ancestor of ancestors) assert(ancestor.expected === ancestor.provenance());
    if (marker.ownerKind === "mobile-session")
      assert(!readdirSync(context.directory).includes(".association-lock"));
    const result = operation();
    checkParentPublications(context.workspacePath, logicalParents);
    return result;
  } finally {
    let failure;
    for (const held of claims.reverse()) {
      try {
        assert(held.expected === identity(held.path));
        rmdirSync(held.path);
      } catch (error) { failure ??= error; }
      finally { if (held.fd !== undefined) closeSync(held.fd); }
    }
    if (failure) throw failure;
  }
}

function publishLease(file, value, initial = false) {
  const staged = initial ? file : join(dirname(file), "." + randomUUID() + ".json");
  const fd = openSync(staged, "wx", 0o600);
  try { writeFileSync(fd, JSON.stringify(value) + "\n"); fsyncSync(fd); }
  finally { closeSync(fd); }
  if (!initial) renameSync(staged, file);
}

/** Delegated borrower only: never changes primary ownership or grants cleanup. */
export function borrowSessionScratch(environment = process.env) {
  const context = resolveSessionScratch(environment);
  if (!context) return null;
  try { return publishBorrower(context); }
  catch { throw new Error("SESSION_SCRATCH_BORROW_FAILED: managed execution protection unavailable"); }
}

function publishBorrower(context) {
  let record, file;
  withBorrowerFences(context, () => {
    // Recheck active primary authority after fencing against release/cleanup.
    resolveSessionScratch({ [SESSION_TMP_CONTEXT]: JSON.stringify(context) });
    const directory = join(context.directory, "leases");
    try { mkdirSync(directory, { mode: 0o700 }); }
    catch (error) { if (error.code !== "EEXIST") throw error; }
    leaseRecords(context);
    const leaseId = randomUUID(), time = new Date().toISOString();
    record = { schemaVersion: 1, ownerId: context.ownerId, workspacePath: context.workspacePath,
      leaseId, state: "active", processIdentity: randomUUID(), createdAt: time, updatedAt: time,
      consumers: ["context-mode-execution"] };
    file = join(directory, leaseId + ".json");
    publishLease(file, record, true);
  });
  let released = false;
  return {
    release() {
      if (released) return;
      withBorrowerFences(context, () => {
        const current = leaseRecords(context).find(value => value.leaseId === record.leaseId);
        assert(current && JSON.stringify(current) === JSON.stringify(record));
        publishLease(file, { ...record, state: "released", consumers: [], updatedAt: new Date().toISOString() });
        released = true;
      });
    },
  };
}
