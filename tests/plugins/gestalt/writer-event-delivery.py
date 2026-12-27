"""Test-only sender replay. This does not filter runtime events or model wakes."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import statistics
import runpy
import time

FIXTURES = Path(__file__).with_name("fixtures")
SEQUENCE = FIXTURES / "writer-event-sequence.json"
EXPECTED = FIXTURES / "writer-event-expected.json"
SOURCE = runpy.run_path(str(Path(__file__).resolve().with_name("writer-replay-source.py")))


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified_identity(event):
    return (isinstance(event, dict)
            and all(isinstance(event.get(key), str) and event[key].strip() for key in ("id", "candidate"))
            and all(type(event.get(key)) is int and event[key] >= 0 for key in ("seq", "atMs"))
            and isinstance(event.get("kinds"), list) and bool(event["kinds"])
            and all(isinstance(kind, str) and kind for kind in event["kinds"])
            and type(event.get("decisionRequired")) is bool)


def pure_stable_handoff(event):
    keys = {"id", "seq", "atMs", "candidate", "kinds", "decisionRequired", "boundary", "evidenceRef"}
    return (verified_identity(event) and set(event) == keys and event["kinds"] == ["stableHandoff"]
            and event["decisionRequired"] is True
            and all(isinstance(event.get(key), str) and event[key].strip() for key in ("boundary", "evidenceRef")))


def progress_only(event):
    """Only explicit, understood, decision-free producer facts qualify."""
    keys = {"id", "seq", "atMs", "candidate", "kinds", "decisionRequired", "note"}
    return (verified_identity(event) and set(event) == keys and event["kinds"] == ["progress"]
            and event["decisionRequired"] is False
            and all(isinstance(event[k], str) and event[k] for k in ("id", "candidate", "note"))
            and type(event["seq"]) is int and type(event["atMs"]) is int)


class Delivery:
    def __init__(self, path, arm="event", progress_available=True):
        self.path = Path(path)
        settings = {"arm": arm, "progressAvailable": progress_available}
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {
            "settings": settings, "packets": {}, "boundaries": {}, "candidate": "c1",
            "audit": [], "visibleProgress": [], "messages": []}
        if self.state["settings"] != settings:
            raise ValueError("retained replay settings changed")

    def save(self):
        self.path.write_bytes(encoded(self.state))

    def receive(self, event, received_at=None):
        event = copy.deepcopy(event)
        data = event if isinstance(event, dict) else {}
        signature = sha(encoded(event))
        identity_verified = verified_identity(event)
        identity = data["id"] if identity_verified else "unidentified-receipt:" + str(len(self.state["audit"]) + 1)
        received_at = data.get("atMs", 0) if received_at is None else received_at
        prior = self.state["packets"].setdefault(identity, [])
        duplicate, conflict = signature in prior, bool(prior) and signature not in prior
        self.state["audit"].append({"event": event, "sha256": signature,
                                    "receivedAtMs": received_at, "duplicate": duplicate, "conflict": conflict})
        if duplicate:
            self.save()
            return None
        prior.append(signature)
        kinds = data.get("kinds")
        kinds = kinds if isinstance(kinds, list) and all(isinstance(x, str) for x in kinds) else ["unknown"]
        if "progress" in kinds:
            self.state["visibleProgress"].append({"id": identity, "atMs": received_at,
                "note": data.get("note"), "channel": "activity" if self.state["settings"]["progressAvailable"] else "commentary"})
        if "candidateSuperseded" in kinds and isinstance(data.get("nextCandidate"), str) and data["nextCandidate"]:
            self.state["candidate"] = data["nextCandidate"]
        stable_duplicate = False
        if pure_stable_handoff(event):
            boundary = json.dumps([event["boundary"], event.get("candidate")])
            meaningful = {k: v for k, v in event.items() if k not in ("id", "seq", "atMs")}
            boundary_signature = sha(encoded(meaningful))
            retained = self.state["boundaries"].get(boundary)
            stable_duplicate = retained == boundary_signature
            conflict = conflict or (retained is not None and not stable_duplicate)
            if retained is None:
                self.state["boundaries"][boundary] = boundary_signature
        suppress = (self.state["settings"]["arm"] == "event"
                    and self.state["settings"]["progressAvailable"] and progress_only(event))
        if not conflict and (stable_duplicate or suppress):
            self.save()
            return None
        message = {"id": identity, "identityVerified": identity_verified, "seq": data.get("seq"), "kinds": kinds,
            "candidate": data.get("candidate"), "candidateCurrent": data.get("candidate") == self.state["candidate"],
            "conflict": conflict, "boundary": data.get("boundary"), "evidenceRef": data.get("evidenceRef"),
            "auditRef": {"path": str(self.path), "receiptIndex": len(self.state["audit"]) - 1},
            "eventSha256": signature, "sourceAtMs": data.get("atMs"), "deliveredAtMs": received_at,
            "reviewAuthority": False}
        self.state["messages"].append(message)
        self.save()
        return message


def replay(path, scenario, arm="event", progress_available=True):
    actor = Delivery(path, arm, progress_available)
    receipts = [(event["atMs"], event) for event in scenario["events"]]
    by_id = {event["id"]: event for event in scenario["events"]}
    receipts += [(receipt["receivedAtMs"], by_id[receipt["id"]]) for receipt in scenario["duplicateReceipts"]]
    started = time.perf_counter()
    for received_at, event in sorted(receipts, key=lambda row: row[0]):
        actor.receive(event, received_at)
        if event["id"] == scenario["reconnectAfter"]:
            actor = Delivery(path, arm, progress_available)
    return {"state": actor.state, "elapsedMs": (time.perf_counter() - started) * 1000}


def compare(directory):
    directory.mkdir(parents=True, exist_ok=False)
    scenario = json.loads(SEQUENCE.read_bytes())
    pairs = []
    for index in range(4):
        order = ["previous", "event"] if index % 2 == 0 else ["event", "previous"]
        arms = {}
        for arm in order:
            path = directory / f"pair-{index}-{arm}.json"
            result = replay(path, scenario, arm)
            state = result["state"]
            arms[arm] = {"sentMessages": len(state["messages"]), "observedMessages": state["messages"],
                "visibleProgress": state["visibleProgress"], "auditReceipts": len(state["audit"]),
                "elapsedMs": result["elapsedMs"], "statePath": str(path), "stateSha256": sha(path.read_bytes())}
        pairs.append({"repetition": index, "armOrder": order, "arms": arms})
    # The independent expected-results key is consulted only after both arms settle.
    expected = json.loads(EXPECTED.read_bytes())
    for pair in pairs:
        for arm in pair["arms"].values():
            messages = arm["observedMessages"]
            ids = [row["id"] for row in messages]
            required = [row for row in messages if row["id"] in expected["requiredDecisionIds"]]
            arm["requiredDecisionOrder"] = [row["id"] for row in required]
            arm["missedDecisions"] = [identity for identity in expected["requiredDecisionIds"] if identity not in ids]
            arm["duplicateDecisions"] = [identity for identity in expected["requiredDecisionIds"] if ids.count(identity) > 1]
            arm["requiredLatencyMs"] = {row["id"]: row["deliveredAtMs"] - row["sourceAtMs"] for row in required}
    fallback = replay(directory / "fallback.json", scenario, progress_available=False)
    root = Path(__file__).resolve().parents[3]
    manifest = {"schemaVersion": 1, "kind": "offline-ordered-sender-replay", "pairs": pairs,
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "freeze": {"sourceIdentity": SOURCE["identity"](root, SOURCE["EVENTS"]),
            "scenario": scenario["scenario"], "suite": "writer-event-delivery-v1", "assertions": expected,
            "scenarioTarget": "synthetic-linux", "python": platform.python_version(), "platform": platform.platform(),
            "historicalScenarioSettings": SOURCE["historical_settings"](),
            "runtimeSettings": None, "executionAuthorization": None,
            "eventSequence": [event["id"] for event in scenario["events"]]},
        "elapsedSpread": {arm: {"minMs": min(values), "medianMs": statistics.median(values), "maxMs": max(values)}
                          for arm in ("previous", "event")
                          for values in [[pair["arms"][arm]["elapsedMs"] for pair in pairs]]},
        "fallback": {"sentMessages": len(fallback["state"]["messages"]),
            "visibleProgress": fallback["state"]["visibleProgress"], "statePath": str(directory / "fallback.json"),
            "sha256": sha((directory / "fallback.json").read_bytes())},
        "unknowns": {"actualModelWakes": None, "providerUsage": None, "actualDeliveryLatency": None,
            "freshWriterInstalledAdherence": None, "nativeWindows": None},
        "delivery": {"sourceOnly": True, "installedPackage": None, "installationChanged": None,
            "freshWriterTrial": None, "freshWriterAuthorization": None,
            "reason": "Installation, runtime and authorization state are not observed by this offline replay."},
        "limits": "Synthetic message routing and virtual event latency only; local elapsed spread includes replay persistence. Runtime filtering belongs to Mobile; retain fallback. No model wake reduction claimed."}
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    import sys
    compare(Path(sys.argv[1]))
