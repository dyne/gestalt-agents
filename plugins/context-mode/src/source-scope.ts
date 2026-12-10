import { execFile } from "node:child_process";
import { readFileSync, realpathSync, statSync } from "node:fs";
import { dirname, isAbsolute, join, relative, sep } from "node:path";
import { parseArgs, promisify } from "node:util";
import { resolveSessionScratch } from "../scripts/session-scratch.mjs";

const exec = promisify(execFile);

function within(root: string, path: string): boolean {
  const rel = relative(root, path);
  return rel !== ".." && !rel.startsWith(".." + sep) && !isAbsolute(rel);
}

function localFile(directory: string, filename: string): string | null {
  try {
    const path = realpathSync(join(directory, filename));
    return within(directory, path) && statSync(path).isFile() ? path : null;
  } catch {
    return null;
  }
}

function cmakeSource(directory: string): string | null {
  const cache = localFile(directory, "CMakeCache.txt");
  if (!cache) return null;
  try {
    if (statSync(cache).size > 1024 * 1024) return null;
    const path = /^CMAKE_HOME_DIRECTORY:INTERNAL=(.+)$/m.exec(readFileSync(cache, "utf8"))?.[1];
    return path && isAbsolute(path) ? realpathSync(path) : null;
  } catch {
    return null;
  }
}

async function gitCheckout(directory: string): Promise<string> {
  const { GIT_DIR, GIT_WORK_TREE, GIT_COMMON_DIR, ...env } = process.env;
  try {
    const result = await exec("git", ["-C", directory, "rev-parse", "--show-toplevel"], {
      env, encoding: "utf8", maxBuffer: 64 * 1024, timeout: 5000,
    });
    return realpathSync(result.stdout.replace(/\r?\n$/, ""));
  } catch {
    throw new Error("Cannot resolve a Git worktree for the selected source. Pass a path in the intended checkout.");
  }
}

export async function sourceScope(args: string[]) {
  const { positionals, values } = parseArgs({
    args,
    allowPositionals: true,
    options: { workspace: { type: "string" }, build: { type: "string" } },
  });
  if (positionals.length > 1)
    throw new Error("Usage: context-mode scope [--workspace ABS] [--build DIR] [SOURCE]");

  const context = resolveSessionScratch();
  if (values.workspace !== undefined && !isAbsolute(values.workspace))
    throw new Error("Pass an absolute workspace to context-mode scope");
  const workspaceHint = values.workspace === undefined ? undefined : realpathSync(values.workspace);
  if (context && workspaceHint !== undefined && workspaceHint !== context.workspacePath)
    throw new Error("Selected workspace differs from the managed session workspace");
  const boundWorkspace = context?.workspacePath ?? workspaceHint;

  function checkPath(path: string) {
    if (boundWorkspace && !within(boundWorkspace, path))
      throw new Error("Selected path is outside the workspace");
    if (context && within(join(context.workspacePath, "tmp", "sessions"), path) &&
        !within(context.directory, path))
      throw new Error("Select a checkout or build from the current session's scratch owner");
  }

  const buildHint = values.build === undefined ? undefined : realpathSync(values.build);
  if (buildHint) checkPath(buildHint);
  const start = realpathSync(positionals[0] ?? process.cwd());
  checkPath(start);
  const activeCmakeSource = positionals.length === 0 ? cmakeSource(buildHint ?? start) : null;
  const target = activeCmakeSource ?? start;
  checkPath(target);
  const checkout = await gitCheckout(statSync(target).isDirectory() ? target : dirname(target));
  checkPath(checkout);
  const workspace = boundWorkspace ?? checkout;
  const candidates = buildHint ? [buildHint]
    : activeCmakeSource ? [start]
    : [checkout, join(checkout, "build")];
  const matchingBuilds: string[] = [];
  for (const candidate of candidates) {
    let directory: string;
    try { directory = realpathSync(candidate); }
    catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") continue;
      throw error;
    }
    if (!within(workspace, directory)) {
      if (buildHint) throw new Error("Build directory is outside the workspace");
      continue;
    }
    checkPath(directory);
    const source = cmakeSource(directory);
    if (source && within(checkout, source) && within(source, target) &&
        await gitCheckout(source) === checkout && !matchingBuilds.includes(directory))
      matchingBuilds.push(directory);
  }
  if (buildHint && matchingBuilds.length === 0)
    throw new Error("Selected build lacks a CMake cache for the selected source checkout");
  const buildDirectory = matchingBuilds.length === 1 ? matchingBuilds[0]! : null;
  const portablePath = (from: string, to: string) =>
    relative(from, to).split(sep).join("/") || ".";
  return {
    workspace,
    checkout,
    checkoutPath: checkout === workspace ? null : portablePath(workspace, checkout),
    relativePath: portablePath(checkout, target),
    buildDirectory,
    buildCandidates: matchingBuilds,
    compileCommands: buildDirectory && localFile(buildDirectory, "compile_commands.json"),
    ctestDirectory: buildDirectory && localFile(buildDirectory, "CTestTestfile.cmake")
      ? buildDirectory : null,
  };
}
