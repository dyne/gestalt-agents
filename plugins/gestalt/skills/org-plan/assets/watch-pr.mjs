import { execFileSync, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";

// The stream is a wake signal only. Never follow URLs or consume verdicts from events.
export function classify(pr, head, required) {
  if (pr.headRefOid !== head || pr.state !== "OPEN") return "changed";
  let pending = false;
  for (const name of required) {
    const matches = pr.statusCheckRollup.filter(check => check.name === name);
    if (matches.length > 1) return "ambiguous";
    const job = matches[0];
    if (job?.status !== "COMPLETED") pending = true;
    else if (job.conclusion !== "SUCCESS") return "failed";
  }
  return pending ? "pending" : "complete";
}

export function watch([url, sha, ...jobs], launch = spawn, read = execFileSync) {
  if (!/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/pull\/[1-9]\d*$/.test(url) ||
      !/^[a-f0-9]{40}$/.test(sha) || !jobs.length || jobs.some(name => !name.trim()))
    throw new Error("Expected GitHub PR URL, full head SHA and required check names");
  const events = ["head", "state", "check_suite.status"]
    .map(kind => `com.github.pull_request.${kind}.changed.v1`).join(",");
  const child = launch("gh", ["event", "listen", "--resource", url, "--event", events,
    "--follow", "--timeout", "1h"], { stdio: ["ignore", "pipe", "pipe"] });
  return new Promise(resolve => {
    let outcome;
    function finish(result) {
      if (outcome) return;
      outcome = result;
      child.kill();
    }
    function reconcile() {
      if (outcome) return;
      try {
        const pr = JSON.parse(read("gh", ["pr", "view", url, "--json",
          "state,headRefOid,statusCheckRollup"], {
          encoding: "utf8", timeout: 30000, stdio: ["ignore", "pipe", "ignore"]
        }));
        const result = classify(pr, sha, jobs);
        if (result !== "pending") finish(result);
      } catch {
        finish("unavailable");
      }
    }
    // gh prints a status line on each attachment, including reconnects.
    for (const stream of [child.stderr, child.stdout])
      createInterface({ input: stream }).on("line", reconcile);
    child.once("error", () => finish("unavailable"));
    child.once("close", code => {
      if (!outcome && code === 8) reconcile();
      resolve(outcome ?? (code === 8 ? "timeout" : "unavailable"));
    });
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const result = await watch(process.argv.slice(2));
  console.log(JSON.stringify({ result, observedAt: new Date().toISOString() }));
  process.exitCode = result === "complete" ? 0 : result === "failed" ? 1 : 2;
}
