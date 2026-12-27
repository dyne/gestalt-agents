"""Offline handoff actor; synthetic counts never represent model invocations."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import runpy
import statistics
import time
import zlib

NOW = "2026-01-02T00:00:00Z"
ASSERTIONS = ("progress-clear", "caption-complete", "badge-correct")
SOURCE = runpy.run_path(str(Path(__file__).resolve().with_name("writer-replay-source.py")))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def instant(value):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else None
    except (AttributeError, ValueError):
        return None


def candidate(label="a"):
    return {"repository": "synthetic/checkout", "branch": "fixture", "head": "a" * 40,
            "base": "b" * 40, "dirtyDigest": sha(label.encode())}


class Handoff:
    def __init__(self, path):
        self.path = Path(path)
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {
            "requests": {}, "runs": {}, "active": None, "last": None,
            "counts": {role: {"requests": 0, "status": 0} for role in ("writer", "root")},
            "deliveries": [], "trace": [], "idle": False}

    def save(self):
        self.path.write_text(json.dumps(self.state, sort_keys=True))

    def request(self, identity, request_id, assertions=ASSERTIONS, suite="configured", environment="fixture-v1"):
        packet = {"candidate": identity, "suite": suite, "environment": environment,
                  "assertions": list(assertions), "writer": "l3"}
        self.state["counts"]["writer"]["requests"] += 1
        if request_id in self.state["requests"]:
            run = self.state["requests"][request_id]
            if self.state["runs"][run]["packet"] != packet:
                raise ValueError("requestId already bound to different scope")
            self.save()
            return run  # known terminal duplicates return history, never restart work
        last = self.state["runs"].get(self.state["last"])
        if self.state["active"] or (last and not last["reconciled"]):
            raise ValueError("settle and reconcile prior run before explicit fresh request")
        run = f"run-{len(self.state['runs']) + 1}"
        self.state["requests"][request_id] = run
        self.state["runs"][run] = {
            "requestId": request_id, "packet": copy.deepcopy(packet),
            "attempt": len(self.state["runs"]) + 1, "result": None,
            "delivered": False, "reconciled": False, "conflicted": False,
            "fallbackWake": 0, "deadline": 3}
        self.state["active"] = self.state["last"] = run
        self.state["idle"] = True
        self.state["counts"]["root"]["requests"] += 1
        self.state["trace"].append(["start", run, identity])
        self.save()  # models durable pre-dispatch binding, not a real transport
        return run

    def tick(self, baseline=False):
        if baseline:
            for role in ("writer", "root"):
                self.state["counts"][role]["status"] += 1
        self.save()

    def wait(self, driver="goal", accepted=False, available=True):
        action = "yield" if available and driver == "autopilot" and accepted else "sameTurn"
        self.state["trace"].append(["wait", action])
        self.save()
        return action

    def fallback(self, run, elapsed):
        if run != self.state["active"]:
            raise ValueError("foreign or settled run")
        row = self.state["runs"][run]
        if elapsed > row["deadline"] or elapsed <= row["fallbackWake"]:
            raise ValueError("duplicate wake or deadline exhausted; outcome unverified")
        row["fallbackWake"] = elapsed
        self.state["counts"]["root"]["status"] += 1
        self.state["trace"].append(["reconcile", run, elapsed])
        self.save()

    def complete(self, run, result):
        row = self.state["runs"].get(run)
        if not row:
            return False
        if row["result"] is not None:
            if row["result"] != result:
                row["conflicted"] = True
                self.save()
                raise ValueError("conflicting terminal event; retain original evidence")
            return False
        if (result.get("runId"), result.get("requestId"), result.get("attempt")) != (
                run, row["requestId"], row["attempt"]):
            return False
        row["result"] = copy.deepcopy(result)
        self.save()
        return True

    def evidence_valid(self, result, now):
        evidence = result.get("evidence")
        if not isinstance(evidence, dict) or not isinstance(evidence.get("path"), str):
            return False
        expiry, clock = instant(evidence.get("expiresAt")), instant(now)
        if not expiry or not clock or expiry <= clock:
            return False
        relative = Path(evidence.get("path", ""))
        path = self.path.parent / relative
        if relative.is_absolute() or ".." in relative.parts or any(p.is_symlink() for p in (path, *path.parents)):
            return False
        if not path.resolve().is_relative_to(self.path.parent.resolve()) or not path.is_file():
            return False
        data = path.read_bytes()
        try:
            findings = json.loads(data)
        except (ValueError, UnicodeError):
            return False
        return (sha(data) == evidence.get("sha256") and isinstance(findings, dict)
                and all(findings.get(key) == result.get(key)
                        for key in ("runId", "requestId", "attempt", "failures", "initialCandidate")))

    def valid(self, row, identity, suite, environment, assertions, now):
        result = row["result"]
        if not result or row["conflicted"]:
            return False
        packet, counts = row["packet"], result.get("counts")
        counts_valid = (isinstance(counts, dict) and set(counts) == {"passed", "failed", "skipped", "total"}
                        and all(type(n) is int and n >= 0 for n in counts.values())
                        and counts["passed"] + counts["failed"] + counts["skipped"] == counts["total"]
                        and counts["passed"] + counts["failed"] > 0)
        failures = result.get("failures")
        failures_valid = isinstance(failures, list) and all(isinstance(x, str) and x for x in failures)
        observed, clock = instant(result.get("observedAt")), instant(now)
        state_valid = counts_valid and failures_valid and (
            (result.get("state") == "passed" and type(result.get("exitCode")) is int
             and result["exitCode"] == 0 and counts["failed"] == 0 and not result.get("failures"))
            or (result.get("state") == "failed" and type(result.get("exitCode")) is int
                and result["exitCode"] != 0 and counts["failed"] > 0
                and len(result.get("failures", [])) >= counts["failed"]))
        return (packet["candidate"] == identity == result.get("initialCandidate") == result.get("finalCandidate")
                and packet["suite"] == suite == result.get("suite")
                and packet["environment"] == environment == result.get("environment")
                and packet["assertions"] == list(assertions) == result.get("coverage")
                and observed is not None and clock is not None and observed <= clock
                and state_valid and self.evidence_valid(result, now))

    def payload(self, run, identity, suite, environment, assertions, now):
        row = self.state["runs"][run]
        result = row["result"]
        valid = self.valid(row, identity, suite, environment, assertions, now)
        return {"runId": run, "requestId": row["requestId"], "writer": row["packet"]["writer"],
                "attempt": row["attempt"], "suite": result.get("suite"), "environment": result.get("environment"),
                "initialCandidate": result.get("initialCandidate"), "finalCandidate": result.get("finalCandidate"),
                "state": result.get("state"), "outcome": result.get("state") if valid else "unresolved",
                "gateEligible": bool(valid and result["state"] == "passed"),
                "exitCode": result.get("exitCode"), "counts": result.get("counts"),
                "coverage": result.get("coverage"), "requiredCoverage": list(assertions),
                "failures": result.get("failures", []),
                "evidence": copy.deepcopy(result["evidence"]) if valid else None,
                "observedAt": result.get("observedAt")}

    def settle(self, run, identity, suite="configured", environment="fixture-v1", assertions=ASSERTIONS, now=NOW):
        row = self.state["runs"].get(run)
        if not row or run != self.state["active"] or row["delivered"] or not row["result"]:
            return None
        delivery = self.payload(run, identity, suite, environment, assertions, now)
        self.state["deliveries"].append(delivery)
        row["delivered"] = True
        self.state["active"] = None
        self.state["idle"] = False
        self.save()
        return delivery

    def reconcile(self, run, confirmed=False):
        row = self.state["runs"][run]
        if not confirmed or not row["delivered"]:
            raise ValueError("unknown or unread outcome cannot authorize a fresh attempt")
        row["reconciled"] = True
        self.save()

    def reuse(self, run, identity, suite="configured", environment="fixture-v1", assertions=ASSERTIONS, now=NOW):
        row = self.state["runs"].get(run)
        if not row or not row["delivered"] or not self.valid(row, identity, suite, environment, assertions, now):
            return None
        return self.payload(run, identity, suite, environment, assertions, now)


def result(actor, run, state="passed", failures=None):
    row = actor.state["runs"][run]
    packet = row["packet"]
    failures = failures if failures is not None else (["check:seeded"] if state == "failed" else [])
    evidence_path = actor.path.parent / f"{run}-findings.json"
    failed = len(failures)
    payload = {"runId": run, "requestId": row["requestId"], "attempt": row["attempt"],
            "initialCandidate": packet["candidate"], "finalCandidate": packet["candidate"],
            "suite": packet["suite"], "environment": packet["environment"], "state": state,
            "coverage": packet["assertions"], "exitCode": None if state == "cancelled" else 1 if failed else 0,
            "counts": None if state == "cancelled" else {"passed": 3 - failed, "failed": failed, "skipped": 0, "total": 3},
            "failures": failures,
            "observedAt": "2026-01-01T00:00:00Z"}
    evidence_path.write_text(json.dumps({key: payload[key] for key in (
        "runId", "requestId", "attempt", "failures", "initialCandidate")}))
    payload["evidence"] = {"path": evidence_path.name, "sha256": sha(evidence_path.read_bytes()),
                           "expiresAt": "2026-02-01T00:00:00Z"}
    return payload


def pixel_trials(directory):
    """Use L1's source generator and independent pixel oracle, never status labels."""
    visual = runpy.run_path(str(Path(__file__).with_name("visual-evidence.py")))
    observe = runpy.run_path(str(Path(__file__).with_name("visual-evidence-test.py")))["observe"]
    directory.mkdir()
    trials = []
    for label, state in (("clean", 0), ("seeded", 1), ("corrected", 0), ("ambiguous", 0), ("cancelled", 0)):
        image, _, regions = visual["scene"](1366, 768, state)
        path = directory / f"{label}.png"
        path.write_bytes(visual["png_image"](image))
        decoded = visual["read_png"](path.read_bytes())
        observations = {a: observe(decoded, {"assertions": regions}, a) for a in ASSERTIONS}
        failures = [a + ":pixel-defect" for a, status in observations.items() if status == "defect"]
        identity = candidate(label)
        identity["dirtyDigest"] = sha(path.read_bytes())
        trials.append({"label": label, "candidate": identity, "failures": failures,
                       "observations": observations, "source": {"path": str(path), "sha256": sha(path.read_bytes())}})
    return trials


def replay(path, trials, baseline=False):
    actor = Handoff(path)
    started = time.perf_counter()
    for index, trial in enumerate(trials):
        identity, request_id = trial["candidate"], f"request-{index + 1}"
        run = actor.request(identity, request_id)
        actor.request(identity, request_id)  # uncertain acknowledgement; same binding
        actor.wait()
        for _ in range(5):
            actor.tick(baseline)
        state = "cancelled" if trial["label"] == "cancelled" else "failed" if trial["failures"] else "passed"
        completed = result(actor, run, state, trial["failures"])
        actor.complete(run, completed)
        if trial["label"] == "ambiguous":
            (path.parent / completed["evidence"]["path"]).write_bytes(b"altered-after-completion")
        actor = Handoff(path)  # reconnect with terminal unread result
        actor.settle(run, identity)
        actor.settle(run, identity)
        actor.reconcile(run, confirmed=True)
    return {"state": actor.state, "elapsedMs": (time.perf_counter() - started) * 1000}


def comparison(directory):
    directory.mkdir(parents=True, exist_ok=False)
    trials = pixel_trials(directory / "pixels")
    pairs = []
    for index in range(4):
        arms = ["previous", "event"] if index % 2 == 0 else ["event", "previous"]
        observed = {}
        for arm in arms:
            root = directory / f"pair-{index}-{arm}"
            root.mkdir()
            replayed = replay(root / "state.json", trials, arm == "previous")
            state = replayed["state"]
            observed[arm] = {"counts": state["counts"], "deliveries": state["deliveries"],
                             "missedActions": len(trials) - len(state["deliveries"]),
                             "duplicateActions": len(state["deliveries"]) - len({d["runId"] for d in state["deliveries"]}),
                             "elapsedMs": replayed["elapsedMs"], "state": str(root / "state.json"),
                             "stateSha256": sha((root / "state.json").read_bytes())}
        pairs.append({"repetition": index, "armOrder": arms, "arms": observed})
    root = Path(__file__).resolve().parents[3]
    manifest = {"schemaVersion": 1, "kind": "offline-scripted-comparison", "pairs": pairs, "trials": trials,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "freeze": {"sourceIdentity": SOURCE["identity"](root, SOURCE["HANDOFF"]),
            "suite": "writer-test-handoff-v1", "syntheticClock": NOW,
            "scenarioTarget": "synthetic-linux", "python": platform.python_version(), "platform": platform.platform(),
            "zlib": zlib.ZLIB_RUNTIME_VERSION, "viewport": [1366, 768], "scaleLabelPercent": 100,
            "historicalScenarioSettings": SOURCE["historical_settings"](),
            "runtimeSettings": None, "executionAuthorization": None,
            "assertions": list(ASSERTIONS), "eventSequence": ["request", "duplicate", "slow-wait", "completion",
                "reconnect", "settlement", "duplicate-delivery", "reconcile", "explicit-next-request"]},
        "spread": {arm: {"minMs": min(values), "medianMs": statistics.median(values), "maxMs": max(values)}
                   for arm in ("previous", "event")
                   for values in [[pair["arms"][arm]["elapsedMs"] for pair in pairs]]},
        "unknowns": {"providerInput": None, "cachedInput": None, "uncachedInput": None, "providerOutput": None,
            "modelInvocations": None, "elapsedToRealDecision": None, "originalViewsByRole": None,
            "nativeWindows": None, "installedAdoption": None},
        "limits": "Synthetic request/status counts and local replay timing only. Pixel failures derive from L1 fixtures; no model/remote trial. Preserve fallback."}
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    import sys
    comparison(Path(sys.argv[1]))
