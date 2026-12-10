import { spawn } from "node:child_process";
import { closeSync, fstatSync, openSync, readSync } from "node:fs";
import { constants } from "node:os";
import { join } from "node:path";
import { createTaskDirectory } from "../scripts/session-scratch.mjs";

const sampleBytes = 64 * 1024;
const diagnostic = /^.*(?:\bfatal(?: error)?:|\berror(?:\s+[A-Z]+\d+)?:|\bAssertionError\b|\bnot ok\s+\d+).*$/im;

function failureOffset(fd: number, size: number): number | null {
  const start = Buffer.alloc(Math.min(sampleBytes, size));
  const readStart = readSync(fd, start, 0, start.length, 0);
  const first = diagnostic.exec(start.subarray(0, readStart).toString("latin1"));
  if (first) return first.index;
  if (size <= sampleBytes) return null;

  const offset = Math.max(readStart, size - sampleBytes);
  const end = Buffer.alloc(size - offset);
  const readEnd = readSync(fd, end, 0, end.length, offset);
  const tail = end.subarray(0, readEnd).toString("latin1");
  // The tail can start in a line already in progress.
  const lineStart = tail.indexOf("\n") + 1;
  const last = lineStart ? diagnostic.exec(tail.slice(lineStart)) : null;
  return last ? offset + lineStart + last.index : null;
}

export async function captureCommand(args: string[]): Promise<number> {
  const separator = args.indexOf("--");
  const workspace = separator === 2 && args[0] === "--workspace" ? args[1] : undefined;
  if ((separator !== 0 && !workspace) || !args[separator + 1])
    throw new Error("Usage: context-mode capture [--workspace ABS] -- COMMAND [ARG...]");

  const [command, ...argv] = args.slice(separator + 1);
  const evidencePath = join(createTaskDirectory(workspace), "command.log");
  const fd = openSync(evidencePath, "wx+", 0o600);
  let spawnError: string | null = null;
  let interrupted: NodeJS.Signals | null = null;
  try {
    const child = spawn(command!, argv, { stdio: ["inherit", fd, fd] });
    const forward = (signal: NodeJS.Signals) => {
      interrupted = signal;
      child.kill(signal);
    };
    process.on("SIGINT", forward);
    process.on("SIGTERM", forward);
    let status: { code: number | null; signal: NodeJS.Signals | null };
    try {
      status = await new Promise((resolve) => {
        child.once("error", (error: NodeJS.ErrnoException) => {
          spawnError = error.code ?? "UNKNOWN";
        });
        child.once("close", (code, signal) => resolve({ code, signal }));
      });
    } finally {
      process.removeListener("SIGINT", forward);
      process.removeListener("SIGTERM", forward);
    }

    const signal = status.signal ?? interrupted;
    const exitCode = signal
      ? 128 + constants.signals[signal]
      : spawnError
        ? spawnError === "ENOENT" ? 127 : 126
        : status.code ?? 1;
    const bytes = fstatSync(fd).size;
    console.log(JSON.stringify({
      exitCode,
      signal,
      spawnError,
      evidencePath,
      bytes,
      diagnosticByteOffset: exitCode === 0 ? null : failureOffset(fd, bytes),
    }));
    return exitCode;
  } finally {
    closeSync(fd);
  }
}
