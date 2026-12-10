import { execFile } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

const exec = promisify(execFile);
const cli = join(import.meta.dirname, "..", "..", "cli.bundle.mjs");
// Use a disposable standalone workspace, not a live Mobile session's owner.
const { GESTALT_SESSION_TMP_CONTEXT, ...env } = process.env;
let workspace: string;

beforeEach(() => {
  workspace = realpathSync(mkdtempSync(join(tmpdir(), "ctx session commands ")));
});
afterEach(() => rmSync(workspace, { recursive: true, force: true }));

async function command(...args: string[]) {
  try {
    const result = await exec(process.execPath, [cli, ...args], { cwd: workspace, env });
    return { status: 0, ...result };
  } catch (error) {
    const { code, stdout, stderr } = error as { code: number; stdout: string; stderr: string };
    return { status: code, stdout, stderr };
  }
}

describe("native command evidence", () => {
  it("preserves both streams, cwd, arguments and failure status without returning raw output", async () => {
    const result = await command("capture", "--workspace", workspace, "--", process.execPath,
      "-e", "console.log(process.cwd());console.log(process.argv[1]);console.log('x'.repeat(150000));console.error('Error: fixture diagnostic');process.exitCode=23",
      "literal $(argument)");
    expect(result.status).toBe(23);
    expect(result.stdout.length).toBeLessThan(1024);
    expect(result.stdout).not.toContain("fixture diagnostic");
    const metadata = JSON.parse(result.stdout);
    expect(metadata).toMatchObject({ exitCode: 23, signal: null, spawnError: null });
    expect(metadata.evidencePath.startsWith(join(workspace, "tmp"))).toBe(true);
    const log = readFileSync(metadata.evidencePath);
    expect(log.length).toBe(metadata.bytes);
    expect(log.toString().startsWith(workspace + "\nliteral $(argument)\n")).toBe(true);
    expect(log.subarray(metadata.diagnosticByteOffset).toString()).toBe("Error: fixture diagnostic\n");
    if (process.platform !== "win32") expect(statSync(metadata.evidencePath).mode & 0o777).toBe(0o600);
  });

  it("distinguishes an empty failing log from a command that never launched", async () => {
    const failure = await command("capture", "--workspace", workspace, "--",
      process.execPath, "-e", "process.exitCode=3");
    expect(failure.status).toBe(3);
    expect(JSON.parse(failure.stdout)).toMatchObject({ bytes: 0, diagnosticByteOffset: null, spawnError: null });
    const missing = await command("capture", "--workspace", workspace, "--", join(workspace, "missing"));
    expect(missing.status).toBe(127);
    expect(JSON.parse(missing.stdout)).toMatchObject({ exitCode: 127, spawnError: "ENOENT" });
  });

  it("requires a workspace outside a managed session before launching", async () => {
    const result = await command("capture", "--", process.execPath, "-e", "console.log('unexpected')");
    expect(result.status).toBe(1);
    expect(result.stderr).toContain("pass the absolute workspace");
    expect(result.stdout).toBe("");
  });
});

async function git(cwd: string, ...args: string[]) {
  await exec("git", ["-C", cwd, ...args], { env });
}

function configureBuild(directory: string, source: string) {
  mkdirSync(directory, { recursive: true });
  writeFileSync(join(directory, "CMakeCache.txt"), `CMAKE_HOME_DIRECTORY:INTERNAL=${source}\n`);
  writeFileSync(join(directory, "CTestTestfile.cmake"), "# fixture\n");
  writeFileSync(join(directory, "compile_commands.json"), "[]\n");
}

describe("checkout and build scope", () => {
  it("maps a linked worktree under tmp to Git, Serena and CTest paths", async () => {
    const primary = join(workspace, "primary");
    mkdirSync(primary);
    await git(primary, "init", "-q");
    await git(primary, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
      "-c", "commit.gpgsign=false", "commit", "-qm", "fixture", "--allow-empty");
    const checkout = join(workspace, "tmp", "worktree with spaces");
    await git(primary, "worktree", "add", "--detach", checkout);
    const source = join(checkout, "example.cpp");
    writeFileSync(source, "");
    const build = join(checkout, "build");
    configureBuild(build, checkout);
    const result = await command("scope", "--workspace", workspace, source);
    expect(result.status, result.stderr).toBe(0);
    expect(JSON.parse(result.stdout)).toEqual({
      workspace, checkout, checkoutPath: "tmp/worktree with spaces", relativePath: "example.cpp",
      buildDirectory: build, buildCandidates: [build], ctestDirectory: build,
      compileCommands: join(build, "compile_commands.json"),
    });
  });

  it("requires a selection for multiple builds and rejects a different checkout's cache", async () => {
    const checkout = join(workspace, "project");
    const sibling = join(workspace, "different");
    for (const root of [checkout, sibling]) {
      mkdirSync(root);
      await git(root, "init", "-q");
    }
    const build = join(checkout, "build");
    configureBuild(checkout, checkout);
    configureBuild(build, checkout);
    const ambiguous = await command("scope", "--workspace", workspace, checkout);
    expect(JSON.parse(ambiguous.stdout)).toMatchObject({ buildDirectory: null, buildCandidates: [checkout, build] });

    const external = join(workspace, "selected-build");
    configureBuild(external, checkout);
    const selected = await command("scope", "--workspace", workspace, "--build", external, checkout);
    expect(JSON.parse(selected.stdout)).toMatchObject({ checkout, buildDirectory: external });
    const inferred = await command("scope", "--workspace", workspace, "--build", external);
    expect(JSON.parse(inferred.stdout)).toMatchObject({ checkout, buildDirectory: external });
    configureBuild(external, sibling);
    const wrong = await command("scope", "--workspace", workspace, "--build", external, checkout);
    expect(wrong.status).toBe(1);
    expect(wrong.stderr).toContain("Selected build lacks a CMake cache for the selected source checkout");
  });

  it("rejects a checkout outside the supplied workspace", async () => {
    const subdir = join(workspace, "selected");
    mkdirSync(subdir);
    const result = await command("scope", "--workspace", subdir, workspace);
    expect(result.status).toBe(1);
    expect(result.stderr).toContain("outside the workspace");
  });
});
