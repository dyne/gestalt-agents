"""Ordered instruction/evidence replay, not real-model adoption or wake metrics."""
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest

M = runpy.run_path(str(Path(__file__).with_name("writer-event-delivery.py")))
SCENARIO = json.loads(M["SEQUENCE"].read_bytes())
EXPECTED = json.loads(M["EXPECTED"].read_bytes())


def verify(manifest):
    """Independent oracle reads actual emitted records, never summary verdicts."""
    assert M["sha"](M["SEQUENCE"].read_bytes()) == EXPECTED["sequenceSha256"]
    originals = {event["id"]: event for event in SCENARIO["events"]}
    for pair in manifest["pairs"]:
        for name, arm in pair["arms"].items():
            messages = arm["observedMessages"]
            ids = [row["id"] for row in messages]
            required = [identity for identity in ids if identity in EXPECTED["requiredDecisionIds"]]
            assert required == EXPECTED["requiredDecisionIds"], (name, "missing, duplicate or reordered decision")
            assert len(messages) == EXPECTED[name + "Messages"]
            assert [row["id"] for row in arm["visibleProgress"]] == EXPECTED["visibleProgressIds"]
            assert arm["auditReceipts"] == EXPECTED["receiptCount"]
            for row in messages:
                original = originals[row["id"]]
                digest = hashlib.sha256(json.dumps(original, sort_keys=True, ensure_ascii=False,
                                                   separators=(",", ":")).encode()).hexdigest()
                assert row["eventSha256"] == digest
                assert row["evidenceRef"] == original.get("evidenceRef")
                assert row["boundary"] == original.get("boundary")
                audit = json.loads(Path(row["auditRef"]["path"]).read_bytes())["audit"]
                assert audit[row["auditRef"]["receiptIndex"]]["event"] == original
                assert len(json.dumps(row).encode()) <= 2048
                if row["id"] in EXPECTED["requiredDecisionIds"]:
                    assert row["deliveredAtMs"] - row["sourceAtMs"] <= EXPECTED["maxRequiredLatencyMs"]
                assert row["reviewAuthority"] is False
            stale = next(row for row in messages if row["id"] == "stale")
            assert stale["candidateCurrent"] is False
    assert manifest["fallback"]["sentMessages"] == EXPECTED["previousMessages"]
    assert [row["id"] for row in manifest["fallback"]["visibleProgress"]] == EXPECTED["visibleProgressIds"]


class WriterEventDelivery(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / "state.json"
        self.actor = M["Delivery"](self.path)

    def event(self, identity):
        return copy.deepcopy(next(event for event in SCENARIO["events"] if event["id"] == identity))

    def test_paired_order_latency_counts_visible_progress_and_unknowns(self):
        manifest = M["compare"](self.root / "pairs")
        verify(manifest)
        for index, pair in enumerate(manifest["pairs"]):
            self.assertEqual(pair["armOrder"], ["previous", "event"] if index % 2 == 0 else ["event", "previous"])
            for arm in pair["arms"].values():
                self.assertEqual(arm["missedDecisions"], [])
                self.assertEqual(arm["duplicateDecisions"], [])
                self.assertTrue(all(value == 0 for value in arm["requiredLatencyMs"].values()))
        self.assertTrue(all(value is None for value in manifest["unknowns"].values()))
        for field in ("installedPackage", "installationChanged", "freshWriterTrial", "freshWriterAuthorization"):
            self.assertIsNone(manifest["delivery"][field])
        self.assertIsNone(manifest["freeze"]["runtimeSettings"])
        self.assertIsNone(manifest["freeze"]["executionAuthorization"])
        self.assertIn("Historical scenario", manifest["freeze"]["historicalScenarioSettings"]["provenance"])
        self.assertFalse((self.root / "pairs/source.patch").exists())
        self.assertEqual({row["path"] for row in manifest["freeze"]["sourceIdentity"]["files"]}, set(M["SOURCE"]["EVENTS"]))

    def test_progress_only_has_audit_and_visible_activity_without_decision_message(self):
        event = self.event("p1")
        self.assertTrue(M["progress_only"](event))
        self.assertIsNone(self.actor.receive(event))
        self.assertEqual(len(self.actor.state["audit"]), 1)
        self.assertEqual(self.actor.state["visibleProgress"][0]["note"], event["note"])
        self.assertEqual(self.actor.state["messages"], [])

    def test_relative_entrypoint_records_current_source_identity(self):
        relative = os.path.relpath(Path(__file__).resolve().with_name("writer-event-delivery.py"))
        loaded = runpy.run_path(relative)
        manifest = loaded["compare"](self.root / "relative")
        verify(manifest)
        self.assertIn("tests/plugins/gestalt/fixtures/writer-event-sequence.json",
                      [row["path"] for row in manifest["freeze"]["sourceIdentity"]["files"]])

    def test_unknown_mixed_incomplete_and_hidden_decisions_fail_open(self):
        variants = [{"kinds": ["futureEvent"]}, {"kinds": ["progress", "unexpectedFailure"]},
                    {"kinds": []}, {"kinds": None}, {"decisionRequired": True},
                    {"requiredUpdate": True}, {"evidenceRef": "new-finding"}]
        for index, changes in enumerate(variants):
            with self.subTest(changes=changes):
                event = {**self.event("p1"), "id": f"unknown-{index}", **changes}
                self.assertFalse(M["progress_only"](event))
                self.assertIsNotNone(self.actor.receive(event))
        incomplete = self.event("p1")
        del incomplete["decisionRequired"]
        self.assertIsNotNone(self.actor.receive(incomplete))
        self.assertIsNotNone(self.actor.receive({"id": "opaque"}))

    def test_unavailable_or_unknown_progress_route_uses_visible_fallback(self):
        for index, available in enumerate((False, None)):
            replay = M["replay"](self.root / f"fallback-{index}.json", SCENARIO, progress_available=available)
            self.assertEqual(len(replay["state"]["messages"]), 42)
            self.assertEqual([x["id"] for x in replay["state"]["visibleProgress"]], EXPECTED["visibleProgressIds"])
            self.assertTrue(all(x["channel"] == "commentary" for x in replay["state"]["visibleProgress"]))

    def test_reconnect_duplicates_and_changed_boundary_are_distinct(self):
        event = self.event("handoff")
        self.assertIsNotNone(self.actor.receive(event))
        self.actor = M["Delivery"](self.path)
        self.assertIsNone(self.actor.receive(event, 125))
        duplicate_boundary = {**event, "id": "another-packet", "seq": 99, "atMs": 126}
        self.assertIsNone(self.actor.receive(duplicate_boundary))
        changed = {**event, "id": "changed", "evidenceRef": "changed-digest"}
        message = self.actor.receive(changed, 127)
        self.assertTrue(message["conflict"])
        self.assertIsNone(self.actor.receive(changed, 128))
        self.assertEqual(len(self.actor.state["messages"]), 2)
        self.assertEqual(len(self.actor.state["audit"]), 5)

    def test_conflicting_progress_packet_is_actionable(self):
        event = self.event("p1")
        self.actor.receive(event)
        message = self.actor.receive({**event, "note": "changed packet"})
        self.assertTrue(message["conflict"])
        self.assertEqual(len(self.actor.state["messages"]), 1)

    def test_boundary_dedup_never_suppresses_distinct_mixed_or_unknown_events(self):
        for index, kinds in enumerate((["stableHandoff", "safety"], ["stableHandoff", "futureEvent"])):
            actor = M["Delivery"](self.root / f"mixed-boundary-{index}.json")
            event = {**self.event("handoff"), "kinds": kinds}
            self.assertIsNotNone(actor.receive(event))
            distinct = {**event, "id": "second", "seq": event["seq"] + 1, "atMs": event["atMs"] + 1}
            self.assertIsNotNone(actor.receive(distinct))
            self.assertEqual(len(actor.state["messages"]), 2)
            self.assertEqual(actor.state["boundaries"], {})
        actor = M["Delivery"](self.root / "unknown-boundary.json")
        event = {**self.event("handoff"), "unknownField": True}
        self.assertIsNotNone(actor.receive(event))
        self.assertIsNotNone(actor.receive({**event, "id": "distinct", "seq": 99}))

    def test_malformed_packets_and_missing_identity_are_always_actionable(self):
        variants = [None, [], "opaque", {}, {"id": []}, {"id": {}}, {"id": None},
                    {"id": 4}, {"id": ""}, {"id": " "}, {"id": True}]
        variants += [{**self.event("handoff"), "id": []},
                     {**self.event("handoff"), "seq": []},
                     {key: value for key, value in self.event("handoff").items() if key != "id"}]
        for index, event in enumerate(variants):
            with self.subTest(event=event):
                path = self.root / f"malformed-{index}.json"
                actor = M["Delivery"](path)
                self.assertFalse(M["progress_only"](event))
                self.assertFalse(M["pure_stable_handoff"](event))
                first = actor.receive(event)
                actor = M["Delivery"](path)
                second = actor.receive(event)
                self.assertIsNotNone(first)
                self.assertIsNotNone(second)
                self.assertFalse(first["identityVerified"])
                self.assertFalse(second["identityVerified"])
                self.assertNotEqual(first["id"], second["id"])
                self.assertEqual(len(actor.state["audit"]), 2)
                self.assertFalse(any(receipt["duplicate"] for receipt in actor.state["audit"]))

    def test_candidate_supersession_and_stale_result_still_reach_root(self):
        self.actor.receive(self.event("superseded"))
        message = self.actor.receive(self.event("stale"))
        self.assertFalse(message["candidateCurrent"])
        self.assertFalse(message["reviewAuthority"])
        self.assertIsNotNone(self.actor.receive(self.event("settled")))

    def test_audit_receipts_survive_reconnect_without_losing_source_order(self):
        observed = M["replay"](self.path, SCENARIO)["state"]
        self.assertEqual(len(observed["audit"]), 44)
        self.assertEqual(sum(row["duplicate"] for row in observed["audit"]), 2)
        facts = [row["event"]["id"] for row in observed["audit"] if not row["duplicate"]]
        self.assertEqual(facts, [event["id"] for event in SCENARIO["events"]])
        self.assertEqual([row["id"] for row in observed["messages"]], EXPECTED["requiredDecisionIds"])

    def test_oracle_rejects_lost_duplicated_delayed_or_reordered_required_events(self):
        manifest = M["compare"](self.root / "negative")
        verify(manifest)
        for mutation in ("drop", "duplicate", "delay", "reorder", "substitute"):
            damaged = copy.deepcopy(manifest)
            messages = damaged["pairs"][0]["arms"]["event"]["observedMessages"]
            if mutation == "drop":
                messages.pop(0)
            elif mutation == "duplicate":
                messages.append(copy.deepcopy(messages[0]))
            elif mutation == "delay":
                messages[0]["deliveredAtMs"] += 1
            elif mutation == "reorder":
                messages[0], messages[1] = messages[1], messages[0]
            else:
                messages[0]["eventSha256"] = "wrong"
            with self.assertRaises(AssertionError, msg=mutation):
                verify(damaged)


if __name__ == "__main__":
    unittest.main(verbosity=2)
