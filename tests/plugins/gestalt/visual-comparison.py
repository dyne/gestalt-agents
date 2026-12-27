"""Offline paired visual-review replay and identity-bound usage qualification.

No provider, private workspace, model launch or Windows target is required.
Scripted pixel observations are qualification data, never measured model quality.
"""
import argparse
import copy
from contextlib import contextmanager
import datetime
import json
from pathlib import Path
import platform
import random
import runpy
import statistics
import time
import zlib

V = runpy.run_path(str(Path(__file__).with_name("visual-evidence.py")))
FIELDS = ("inputTokens", "cachedInputTokens", "outputTokens")
IDENTITY = ("sessionId", "runtimeId", "threadId", "actor")


def unknown_usage(reason):
    return {"requests": None, **{k: None for k in FIELDS}, "uncachedInputTokens": None,
            "reason": reason}


def counter(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 2**53 - 1


def usage_delta(start, end, expected):
    """Subtract cumulative total once per exact trial/thread; ignore last snapshots."""
    if not start or not end:
        return unknown_usage("missing trial-bound start/end snapshot")
    try:
        if not isinstance(expected, dict) or any(not isinstance(expected.get(k), str) or
                not expected[k].strip() or expected[k] != expected[k].strip()
                for k in (*IDENTITY, "trialId")):
            return unknown_usage("blank or malformed trial/actor identity")
        facts = (start["fact"], end["fact"])
        for boundary, capture in (("start", start), ("end", end)):
            fact = capture["fact"]
            if (capture["trialId"] != expected["trialId"] or capture["boundary"] != boundary or
                    fact["kind"] != "providerUsage" or fact["scope"] != "threadUsageSnapshot"):
                return unknown_usage("wrong trial boundary or snapshot scope")
            identity = fact["identity"]
            if any(not expected.get(k) or identity.get(k) != expected[k] for k in IDENTITY):
                return unknown_usage("missing or mismatched session/runtime/thread/actor")
            if identity["actor"] not in ("root", "child"):
                return unknown_usage("ambiguous actor")
        times = [datetime.datetime.fromisoformat(f["occurredAt"].replace("Z", "+00:00")) for f in facts]
        if any(t.tzinfo is None for t in times) or times[0] >= times[1]:
            return unknown_usage("ambiguous or reversed snapshot times")
        totals = [{k: f["total"].get(k, {}).get("value") for k in FIELDS} for f in facts]
        for f, values in zip(facts, totals):
            for k, value in values.items():
                measurement = f["total"].get(k, {})
                if value is not None and (not counter(value) or measurement.get("unit") != "tokens" or
                        measurement.get("source") != f"tokenUsage.total.{k}"):
                    return unknown_usage("invalid counter provenance")
            if (all(values[k] is not None for k in FIELDS[:2]) and
                    values["cachedInputTokens"] > values["inputTokens"]):
                return unknown_usage("cached input exceeds input")
        if any(a[k] is not None and b[k] is not None and b[k] < a[k]
               for a, b in [totals] for k in FIELDS):
            return unknown_usage("cumulative counters reset")
        result = {k: totals[1][k] - totals[0][k]
                  if all(t[k] is not None for t in totals) else None for k in FIELDS}
        if (all(result[k] is not None for k in FIELDS[:2]) and
                result["cachedInputTokens"] > result["inputTokens"]):
            return unknown_usage("cached delta exceeds input delta")
        result["uncachedInputTokens"] = (result["inputTokens"] - result["cachedInputTokens"]
            if all(result[k] is not None for k in FIELDS[:2]) else None)
        # Requests are not in Mobile ProviderUsageFact. An independently captured
        # cumulative request count is optional and must share these boundaries.
        requests = [capture.get("requests") for capture in (start, end)]
        if all(counter(n) for n in requests):
            if requests[1] < requests[0]:
                return unknown_usage("request counter reset")
            result["requests"] = requests[1] - requests[0]
        else:
            result["requests"] = None
        result["reason"] = None if all(value is not None for value in result.values()) else "missing fields remain unknown"
        return result
    except (KeyError, TypeError, ValueError, AttributeError):
        return unknown_usage("malformed usage evidence")


def combined_usage(actors):
    """Recompute from independent actor captures; never aggregate relabeled deltas."""
    if not isinstance(actors, dict) or set(actors) != {"writer", "root"}:
        return unknown_usage("both actor boundaries required")
    if any(not isinstance(actors[role], dict) or not isinstance(actors[role].get("identity"), dict)
           for role in ("writer", "root")):
        return unknown_usage("malformed actor captures")
    identities = [actors[role]["identity"] for role in ("writer", "root")]
    if (identities[0].get("actor") != "child" or identities[1].get("actor") != "root" or
            any(not identities[0].get(k) or identities[0].get(k) != identities[1].get(k)
                for k in ("sessionId", "runtimeId", "trialId")) or
            not identities[0].get("threadId") or not identities[1].get("threadId") or
            identities[0]["threadId"] == identities[1]["threadId"]):
        return unknown_usage("incompatible or duplicate actor identity")
    deltas = [usage_delta(actors[role].get("start"), actors[role].get("end"), actors[role]["identity"])
              for role in ("writer", "root")]
    fields = (*FIELDS, "uncachedInputTokens", "requests")
    result = {k: sum(delta[k] for delta in deltas)
              if all(delta[k] is not None for delta in deltas) else None
              for k in fields}
    result["reason"] = None if all(value is not None for value in result.values()) else "incomplete actor coverage"
    return result


@contextmanager
def retain_trial(output):
    """Keep completion/failure/cancellation metadata and every existing artifact."""
    output.mkdir(parents=True, exist_ok=True)
    if (output / "trial-status.json").exists():
        raise FileExistsError("preserve existing trial; use a new output directory")
    record = {"kind": "offline-scripted-comparison", "status": "incomplete",
              "startedAt": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    V["write_json"](output / "trial-status.json", record)
    try:
        yield
        record["status"] = "completed"
    except KeyboardInterrupt:
        record["status"] = "cancelled"
        raise
    except Exception as error:
        record.update(status="failed", errorType=type(error).__name__)
        raise
    finally:
        record["completedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        V["write_json"](output / "trial-status.json", record)


def blinded_case(case, assertion, view):
    """Only visual input and assertion geometry reach the scripted observer."""
    bounds = case["assertions"][assertion].copy()
    if view == "preview":
        x, y, _, _ = case["preview"]["bounds"]
        bounds[0] -= x
        bounds[1] -= y
    return {"id": case["id"], "assertions": {assertion: bounds}}


def phase_requirements(manifest, case_order, changed=False):
    """Trusted phase criteria are separate from submitted observation reports."""
    return {case["id"]: {assertion: {
        "revision": 2 if changed and (case["id"], assertion) == (case_order[0], "progress-clear") else 1,
        "requireOriginal": changed and (case["id"], assertion) == (case_order[0], "progress-clear")}
        for assertion in V["ASSERTIONS"]} for case in manifest["cases"]}


def actor_pass(directory, manifest, arm, role, observer, case_order, previous=None):
    """Writer policy stays fixed in both arms. One changed criterion forces a reread."""
    began = time.perf_counter()
    reports, trace, images = [], [], {}
    counts = dict(originalViews=0, repeatedOriginalViews=0, previewViews=0,
                  transportBytes=0, pixels=0, escalations=0, reusedAssertions=0)
    prior = {(r["case"], r["assertion"]): r for r in previous["reports"]} if previous else {}
    prior_originals = {event["case"] for event in previous["trace"] if event["view"] == "original"} if previous else set()
    changed = (case_order[0], "progress-clear")
    requirements = phase_requirements(manifest, case_order, previous is not None)

    def retrieve(case, view):
        identity = (case["id"], view)
        if identity not in images:
            artifact = case[view]
            data = V["read_artifact"](directory, artifact)
            if V["sha"](data) != artifact["sha256"]:
                raise ValueError("retrieval digest mismatch")
            images[identity] = V["read_png"](data)
            w, h = images[identity][:2]
            counts["transportBytes"] += len(data)
            counts["pixels"] += w * h
            counts["originalViews" if view == "original" else "previewViews"] += 1
            counts["repeatedOriginalViews"] += view == "original" and case["id"] in prior_originals
            trace.append({"case": case["id"], "view": view, "sha256": artifact["sha256"], "bytes": len(data)})
        return images[identity]

    by_id = {c["id"]: c for c in manifest["cases"]}
    for case_id in case_order:
        case = by_id[case_id]
        for assertion in V["ASSERTIONS"]:
            revised = previous is not None and (case_id, assertion) == changed
            old = prior.get((case_id, assertion))
            criterion = requirements[case_id][assertion]
            if old:
                if V["qualify"](directory, manifest, old, expected_revision=criterion["revision"],
                                require_original=criterion["requireOriginal"])["result"] != "unresolved":
                    reports.append(copy.deepcopy(old))
                    counts["reusedAssertions"] += 1
                    continue
            view = "original" if role == "writer" or arm == "full-image" or revised else "preview"
            if view == "preview":
                retrieve(case, view)
                if assertion not in case["preview"]["assertionIds"]:
                    counts["escalations"] += 1
                    view = "original"
            image = retrieve(case, view)
            result = observer(image, blinded_case(case, assertion, view), assertion)
            report = V["report_for"](manifest, case, assertion, result, view == "original")
            report["assertionRevision"] = criterion["revision"]
            reports.append(report)
    return {"reports": reports, "trace": trace, "counts": counts, "requirements": requirements,
            "requirementsSha256": V["sha"](V["encoded"](requirements)),
            "elapsedMs": (time.perf_counter() - began) * 1000,
            "providerUsage": unknown_usage("no authorized trial-bound provider snapshots"),
            "requests": None, "testSubmissions": 0, "statusRequests": 0,
            "counterScope": "scripted retrieval only; provider requests unknown"}


def run_arm(directory, manifest, arm, observer, case_order):
    started = time.perf_counter()
    actors = {}
    # First-pass delegation exists in both arms; supervisor retrieval is the variable.
    for role in ("writer", "root"):
        actors[role] = {"first": actor_pass(directory, manifest, arm, role, observer, case_order)}
    for role in ("writer", "root"):
        actors[role]["changedAssertion"] = actor_pass(directory, manifest, arm, role, observer,
                                                     case_order, actors[role]["first"])
    for phase in ("first", "changedAssertion"):
        writer_originals = {event["case"] for event in actors["writer"][phase]["trace"]
                            if event["view"] == "original"}
        actors["writer"][phase]["counts"]["originalViewsAfterWriter"] = 0
        actors["root"][phase]["counts"]["originalViewsAfterWriter"] = sum(
            event["case"] in writer_originals and event["view"] == "original"
            for event in actors["root"][phase]["trace"])
    disagreements = {phase: sum(a["result"] != b["result"] for a, b in zip(
        actors["writer"][phase]["reports"], actors["root"][phase]["reports"]))
        for phase in ("first", "changedAssertion")}
    return {"arm": arm, "actors": actors, "disagreements": disagreements,
            "elapsedMs": (time.perf_counter() - started) * 1000,
            "combinedProviderUsage": unknown_usage("both actor snapshot boundaries unavailable"),
            "freshContextVerification": None, "effectiveModelSettings": None}


def replay(directory, output, observer, repetitions=4, model="gpt-6.1-sol", effort="medium"):
    if repetitions < 2:
        raise ValueError("at least two paired repetitions required")
    output.mkdir(parents=True, exist_ok=True)
    if any(path.name != "trial-status.json" for path in output.iterdir()):
        raise FileExistsError("preserve existing artifacts; use a new output directory")
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    public = manifest_path.read_bytes()
    if any(secret in public for secret in (b'"expected"', b'"defect"')):
        raise ValueError("answer key leaked into public manifest")
    results = []
    for repetition in range(repetitions):
        order = [c["id"] for c in manifest["cases"]]
        random.Random(100 + repetition).shuffle(order)
        arms = ("full-image", "artifact-first") if repetition % 2 == 0 else ("artifact-first", "full-image")
        pair = []
        # Neither the key nor expected results enters either actor context.
        for arm in arms:
            pair.append(run_arm(directory, manifest, arm, observer, order))
        # Read the separate scoring key only after both arms have settled.
        for result in pair:
            scoring_started = time.perf_counter()
            for role, phases in result["actors"].items():
                for phase, observed in phases.items():
                    reports = output / f"pair-{repetition}-{result['arm']}-{role}-{phase}.json"
                    V["write_json"](reports, observed.pop("reports"))
                    observed["reports"] = {"path": reports.name, "sha256": V["sha"](reports.read_bytes())}
                    observed["score"] = V["score"](directory, manifest_path, directory / "expected-results.json",
                                                    json.loads(reports.read_bytes()), observed["requirements"])
            result["scoringMs"] = (time.perf_counter() - scoring_started) * 1000
            result["elapsedMs"] += result["scoringMs"]
        results.append({"repetition": repetition, "armOrder": list(arms), "caseOrder": order, "arms": pair})
    spread = {}
    for arm in ("full-image", "artifact-first"):
        samples = [a["elapsedMs"] for pair in results for a in pair["arms"] if a["arm"] == arm]
        spread[arm] = {"minMs": min(samples), "medianMs": statistics.median(samples), "maxMs": max(samples)}
    report = {"schemaVersion": 1, "kind": "offline-scripted-comparison", "candidate": manifest["candidate"],
        "freeze": {"manifestSha256": V["sha"](public), "suite": "visual-comparison-v1",
            "target": "synthetic-linux", "python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
            "requestedModel": model, "requestedEffort": effort, "effectiveSettings": None,
            "assertions": list(V["ASSERTIONS"]), "eventSequence": ["writer-first-pass", "root-review", "changed-assertion", "reuse-unrelated"]},
        "pairs": results, "elapsedSpread": spread,
        "liveEvidence": {"freshBlindedTrials": None, "providerUsage": None, "nativeWindows": None,
            "elapsedTimeToDecision": None, "fixturePreparationMs": None,
            "verificationDiskBytes": None,
            "reason": "no authorized fresh trial launcher or per-actor boundary snapshots; no additional models launched"},
        "recommendation": "retain full-image fallback; model quality/token improvement unverified"}
    V["write_json"](output / "comparison.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repetitions", type=int, default=4)
    args = parser.parse_args()
    oracle = runpy.run_path(str(Path(__file__).with_name("visual-evidence-test.py")))["observe"]
    with retain_trial(args.output):
        result = replay(args.directory, args.output, oracle, args.repetitions)
    print(json.dumps({"kind": result["kind"], "pairedRepetitions": len(result["pairs"]),
                      "report": str(args.output / "comparison.json"), "liveEvidence": result["liveEvidence"]}))


if __name__ == "__main__":
    main()
