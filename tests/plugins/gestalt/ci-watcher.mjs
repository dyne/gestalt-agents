import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import { PassThrough } from "node:stream";
import test from "node:test";
import { watch, classify } from "../../../plugins/gestalt/skills/org-plan/assets/watch-pr.mjs";

const sha = "a".repeat(40);
const args = ["https://github.com/o/r/pull/42", sha, "win", "mac"];
const job = (name, conclusion = "SUCCESS") => ({ name, conclusion, status: "COMPLETED" });
const pr = (...jobs) => ({ state: "OPEN", headRefOid: sha, statusCheckRollup: jobs });
function fixture() {
  const stream = Object.assign(new EventEmitter(), {
    stdout: new PassThrough(), stderr: new PassThrough(),
    kill() { queueMicrotask(() => this.emit("close", null)); },
  });
  let state = pr(), reads = 0;
  const result = watch(args, () => stream, () => { reads++; return JSON.stringify(state); });
  return { stream, result, reads: () => reads, set: value => { state = value; } };
}
test("checks on attach, duplicate events and reconnect only", async () => {
  const f = fixture();
  f.stream.stderr.write("attached\n");
  f.stream.stdout.write("{}\n{}\n");
  assert.equal(f.reads(), 3);
  f.set(pr(job("win"), job("mac")));
  f.stream.stderr.write("reattached\n");
  assert.equal(await f.result, "complete");
  assert.equal(f.reads(), 4);
});
test("fails early even when a sibling job is absent", async () => {
  const f = fixture();
  f.set(pr(job("mac", "FAILURE")));
  f.stream.stdout.write("{}\n");
  assert.equal(await f.result, "failed");
});
test("changed heads, duplicate names and skipped jobs cannot pass", () => {
  assert.equal(classify(pr(), "b".repeat(40), ["win"]), "changed");
  assert.equal(classify(pr(job("win"), job("win")), sha, ["win"]), "ambiguous");
  assert.equal(classify(pr(job("win", "SKIPPED")), sha, ["win"]), "failed");
});
test("deadline and unsupported CLI never certify success", async () => {
  for (const [code, expected] of [[8, "timeout"], [1, "unavailable"]]) {
    const f = fixture();
    f.stream.emit("close", code);
    assert.equal(await f.result, expected);
  }
});
