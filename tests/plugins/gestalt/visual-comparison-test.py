"""Paired retrieval replay and cumulative usage boundaries; no model simulation."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

C = runpy.run_path(str(Path(__file__).with_name("visual-comparison.py")))
V = C["V"]
OBSERVE = runpy.run_path(str(Path(__file__).with_name("visual-evidence-test.py")))["observe"]


def identity(role="root", thread="root-thread"):
    return dict(sessionId="fixture-session", runtimeId="fixture-runtime", threadId=thread,
                actor=role, trialId="pair-0/full-image")


def snapshot(boundary, expected, totals, requests=0):
    return {"trialId": expected["trialId"], "boundary": boundary, "requests": requests,
        "fact": {"kind": "providerUsage", "scope": "threadUsageSnapshot",
            "identity": {k: expected[k] for k in C["IDENTITY"]},
            "occurredAt": "2026-12-27T00:00:00Z" if boundary == "start" else "2026-12-27T00:01:00Z",
            "total": {k: {"value": value, "unit": "tokens", "source": f"tokenUsage.total.{k}"}
                      for k, value in zip(C["FIELDS"], totals)},
            "last": {k: {"value": 99999999} for k in C["FIELDS"]}}}


class UsageBoundaries(unittest.TestCase):
    def setUp(self):
        self.identity = identity()
        self.start = snapshot("start", self.identity, (1000, 400, 100), 10)
        self.end = snapshot("end", self.identity, (1400, 650, 200), 12)

    def test_cumulative_delta_once_cached_subset_and_output(self):
        delta = C["usage_delta"](self.start, self.end, self.identity)
        self.assertEqual(delta, dict(inputTokens=400, cachedInputTokens=250,
            uncachedInputTokens=150, outputTokens=100, requests=2, reason=None))
        # last snapshot and reasoning output must not inflate cumulative output.
        self.end["fact"]["total"]["reasoningOutputTokens"] = {"value": 90}
        self.assertEqual(C["usage_delta"](self.start, self.end, self.identity), delta)

    def test_missing_reset_and_invalid_counter_are_unknown(self):
        self.assertIsNone(C["usage_delta"](None, self.end, self.identity)["inputTokens"])
        for field, value in (("inputTokens", 900), ("cachedInputTokens", 2000),
                             ("outputTokens", -1), ("inputTokens", True), ("inputTokens", 2**53)):
            with self.subTest(field=field, value=value):
                changed = copy.deepcopy(self.end)
                changed["fact"]["total"][field]["value"] = value
                self.assertIsNone(C["usage_delta"](self.start, changed, self.identity)["inputTokens"])

    def test_identity_trial_boundary_and_time_mismatch(self):
        for field in C["IDENTITY"]:
            changed = copy.deepcopy(self.end)
            changed["fact"]["identity"][field] = "different"
            self.assertIsNone(C["usage_delta"](self.start, changed, self.identity)["inputTokens"])
        for field, value in (("trialId", "other-arm"), ("boundary", "start")):
            changed = copy.deepcopy(self.end)
            changed[field] = value
            self.assertIsNone(C["usage_delta"](self.start, changed, self.identity)["inputTokens"])
        changed = copy.deepcopy(self.end)
        changed["fact"]["occurredAt"] = self.start["fact"]["occurredAt"]
        self.assertIsNone(C["usage_delta"](self.start, changed, self.identity)["inputTokens"])

    def test_missing_field_stays_unknown_and_requests_not_in_provider_fact(self):
        del self.end["fact"]["total"]["cachedInputTokens"]
        del self.end["requests"]
        result = C["usage_delta"](self.start, self.end, self.identity)
        self.assertEqual(result["inputTokens"], 400)
        self.assertIsNone(result["cachedInputTokens"])
        self.assertIsNone(result["uncachedInputTokens"])
        self.assertIsNone(result["requests"])

    def test_cached_delta_subset_and_provenance(self):
        self.end["fact"]["total"]["cachedInputTokens"]["value"] = 850
        self.assertIsNone(C["usage_delta"](self.start, self.end, self.identity)["inputTokens"])
        self.setUp()
        self.end["fact"]["total"]["inputTokens"]["source"] = "tool.estimated"
        self.assertIsNone(C["usage_delta"](self.start, self.end, self.identity)["inputTokens"])

    def test_combined_requires_both_roles_distinct_threads_same_trial(self):
        child = identity("child", "child-thread")
        actors = {"root": {"identity": self.identity, "start": self.start, "end": self.end},
                  "writer": {"identity": child, "start": snapshot("start", child, (10, 4, 1), 1),
                             "end": snapshot("end", child, (310, 104, 101), 6)}}
        self.assertEqual(C["combined_usage"](actors)["inputTokens"], 700)
        self.assertEqual(C["combined_usage"](actors)["uncachedInputTokens"], 350)
        self.assertEqual(C["combined_usage"](actors)["requests"], 7)
        self.assertIsNone(C["combined_usage"]({"root": actors["root"]})["inputTokens"])
        for field, value in (("threadId", "root-thread"), ("runtimeId", "other"),
                             ("trialId", "other"), ("actor", "root")):
            changed = copy.deepcopy(actors)
            changed["writer"]["identity"][field] = value
            self.assertIsNone(C["combined_usage"](changed)["inputTokens"])
        actors["writer"]["end"] = None
        self.assertIsNone(C["combined_usage"](actors)["inputTokens"])

    def test_relabeled_root_delta_and_root_captures_cannot_double_usage(self):
        root_delta = C["usage_delta"](self.start, self.end, self.identity)
        child = identity("child", "child-thread")
        actors = {"root": {"identity": self.identity, "delta": root_delta},
                  "writer": {"identity": child, "delta": root_delta}}
        self.assertIsNone(C["combined_usage"](actors)["inputTokens"])
        # Relabeling an outer identity cannot relabel the actual fact boundaries.
        for actor in actors.values():
            actor.update(start=self.start, end=self.end)
        self.assertIsNone(C["combined_usage"](actors)["inputTokens"])
        for malformed in (None, [], {}, {"root": None, "writer": {}},
                          {"root": {}, "writer": []}, [("root", actors["root"])] * 2):
            self.assertIsNone(C["combined_usage"](malformed)["inputTokens"])

    def test_blank_trial_identity_rejected_at_boundaries(self):
        for value in ("", " ", None, [], 42):
            expected = dict(self.identity, trialId=value)
            start, end = copy.deepcopy(self.start), copy.deepcopy(self.end)
            start["trialId"] = end["trialId"] = value
            self.assertIsNone(C["usage_delta"](start, end, expected)["inputTokens"])

    def test_trial_retention_on_failure_and_cancel(self):
        with tempfile.TemporaryDirectory(prefix="visual-retention-") as temp:
            path = Path(temp)
            for error, status in ((RuntimeError, "failed"), (KeyboardInterrupt, "cancelled")):
                with self.assertRaises(error):
                    with C["retain_trial"](path / status):
                        (path / status / "partial-observations.json").write_text("{}")
                        record = json.loads((path / status / "trial-status.json").read_text())
                        self.assertEqual(record["status"], "incomplete")
                        raise error()
                self.assertEqual(json.loads((path / status / "trial-status.json").read_text())["status"], status)
                self.assertTrue((path / status / "partial-observations.json").is_file())
                previous = (path / status / "trial-status.json").read_bytes()
                with self.assertRaises(FileExistsError):
                    with C["retain_trial"](path / status):
                        self.fail("an existing trial was overwritten")
                self.assertEqual((path / status / "trial-status.json").read_bytes(), previous)


class PairedReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="visual-comparison-")
        cls.directory = Path(cls.temp.name)
        cls.fixtures = cls.directory / "fixtures"
        cls.manifest, _ = V["generate"](cls.fixtures)
        cls.result = C["replay"](cls.fixtures, cls.directory / "report", OBSERVE, 4)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_paired_alternating_order_and_identical_coverage(self):
        for index, pair in enumerate(self.result["pairs"]):
            self.assertEqual(pair["armOrder"], ["full-image", "artifact-first"] if index % 2 == 0
                             else ["artifact-first", "full-image"])
            self.assertEqual(set(pair["caseOrder"]), {c["id"] for c in self.manifest["cases"]})
            self.assertEqual(len(pair["caseOrder"]), 24)
            for arm in pair["arms"]:
                self.assertEqual(arm["disagreements"], {"first": 0, "changedAssertion": 0})
                for phases in arm["actors"].values():
                    for phase in phases.values():
                        self.assertEqual(phase["score"], dict(correct=72, escalations=0, missing=0,
                            duplicates=0, missedDefects=0, falseAlarms=0))
                        self.assertIsNone(phase["providerUsage"]["inputTokens"])

    def test_writer_unchanged_root_escalates_every_badge(self):
        for pair in self.result["pairs"]:
            full, preview = sorted(pair["arms"], key=lambda arm: arm["arm"] == "artifact-first")
            self.assertEqual(full["actors"]["writer"]["first"]["counts"],
                             preview["actors"]["writer"]["first"]["counts"])
            baseline = full["actors"]["root"]["first"]["counts"]
            artifact = preview["actors"]["root"]["first"]["counts"]
            self.assertEqual(baseline["originalViews"], 24)
            self.assertEqual((artifact["originalViews"], artifact["previewViews"], artifact["escalations"]), (24, 24, 24))
            self.assertGreater(artifact["transportBytes"], baseline["transportBytes"])
            self.assertEqual(artifact["originalViewsAfterWriter"], 24)
            self.assertEqual(baseline["originalViewsAfterWriter"], 24)

    def test_changed_assertion_reuses_only_unchanged_71(self):
        for pair in self.result["pairs"]:
            for arm in pair["arms"]:
                for phases in arm["actors"].values():
                    changed = phases["changedAssertion"]["counts"]
                    self.assertEqual(changed["reusedAssertions"], 71)
                    self.assertEqual(changed["originalViews"], 1)
                    self.assertEqual(changed["repeatedOriginalViews"], 1)

    def test_changed_phase_rejects_stale_revision_and_substituted_preview(self):
        order = [c["id"] for c in self.manifest["cases"]]
        case = self.manifest["cases"][0]
        requirement = C["phase_requirements"](self.manifest, order, True)
        stale = V["report_for"](self.manifest, case, "progress-clear", "pass")
        stale["assertionRevision"] = 1
        for revision, original in ((1, False), (2, False), (1, True)):
            report = V["report_for"](self.manifest, case, "progress-clear", "pass", original)
            report["assertionRevision"] = revision
            result = V["score"](self.fixtures, self.fixtures / "manifest.json",
                self.fixtures / "expected-results.json", [report], requirement)
            self.assertEqual((result["correct"], result["escalations"]), (0, 1))
        for missing in (None, {}, {case["id"]: None}, []):
            result = V["score"](self.fixtures, self.fixtures / "manifest.json",
                self.fixtures / "expected-results.json", [stale], missing)
            self.assertEqual(result["escalations"], 1)
        # Reuse of the submitted initial reports must reject the changed one.
        first = C["actor_pass"](self.fixtures, self.manifest, "artifact-first", "root", OBSERVE, order)
        second = C["actor_pass"](self.fixtures, self.manifest, "artifact-first", "root", OBSERVE, order, first)
        self.assertEqual(second["counts"]["reusedAssertions"], 71)
        new = next(r for r in second["reports"] if r["case"] == case["id"] and r["assertion"] == "progress-clear")
        self.assertEqual((new["assertionRevision"], new["view"]), (2, "original"))

    def test_observer_never_receives_unconfined_artifacts(self):
        case_id = self.manifest["cases"][0]["id"]
        original = self.fixtures / self.manifest["cases"][0]["original"]["path"]
        with tempfile.TemporaryDirectory(prefix="visual-outside-") as temp:
            outside = Path(temp) / "outside.png"
            outside.write_bytes(original.read_bytes())
            link = self.fixtures / "symlink.png"
            link.symlink_to(outside)
            try:
                for view, path in (("original", str(outside)), ("original", "symlink.png"),
                                   ("original", "../outside.png"), ("preview", str(outside)),
                                   ("preview", "symlink.png")):
                    with self.subTest(view=view, path=path):
                        manifest = copy.deepcopy(self.manifest)
                        manifest["cases"][0][view]["path"] = path
                        calls = []
                        def observer(*args):
                            calls.append(args)
                            return "pass"
                        with self.assertRaisesRegex(ValueError, "outside authorized"):
                            C["actor_pass"](self.fixtures, manifest, "artifact-first",
                                "writer" if view == "original" else "root", observer, [case_id])
                        self.assertEqual(calls, [])
            finally:
                link.unlink()

    def test_seeded_failure_corrected_candidate_ambiguity_and_reconnect(self):
        case = next(c for c in self.manifest["cases"] if OBSERVE(
            V["read_png"]((self.fixtures / c["original"]["path"]).read_bytes()), c, "badge-correct") == "defect")
        prior = V["report_for"](self.manifest, case, "badge-correct", "defect", True)
        self.assertEqual(V["qualify"](self.fixtures, self.manifest, prior)["result"], "defect")
        with tempfile.TemporaryDirectory(prefix="visual-correction-") as temp:
            path = Path(temp)
            corrected = copy.deepcopy(self.manifest)
            corrected["candidate"]["diffDigest"] = V["sha"](b"corrected synthetic badge input")
            current = next(c for c in corrected["cases"] if c["id"] == case["id"])
            image, bounds, _ = V["scene"](*case["viewport"], 0)
            for view, pixels in (("original", image), ("preview", V["crop"](image, bounds))):
                data = V["png_image"](pixels)
                (path / current[view]["path"]).write_bytes(data)
                current[view]["sha256"] = V["sha"](data)
            current["preview"]["parentSha256"] = current["original"]["sha256"]
            observation = OBSERVE(image, current, "badge-correct")
            self.assertEqual(observation, "pass")
            report = V["report_for"](corrected, current, "badge-correct", observation, True)
            self.assertEqual(V["qualify"](path, corrected, report)["result"], "pass")
            self.assertEqual(V["qualify"](path, corrected, prior)["result"], "unresolved")
            report["result"] = "unresolved"
            V["write_json"](path / "reconnect.json", report)
            retained = json.loads((path / "reconnect.json").read_bytes())
            self.assertEqual(V["qualify"](path, corrected, retained)["result"], "unresolved")

    def test_key_hidden_observer_context_and_live_claims_unknown(self):
        case = self.manifest["cases"][0]
        context = C["blinded_case"](case, "progress-clear", "preview")
        self.assertEqual(set(context), {"id", "assertions"})
        self.assertNotIn("expected", json.dumps(context))
        self.assertIsNone(self.result["liveEvidence"]["freshBlindedTrials"])
        self.assertIsNone(self.result["liveEvidence"]["providerUsage"])
        self.assertIn("unverified", self.result["recommendation"])
        for arm in ("full-image", "artifact-first"):
            spread = self.result["elapsedSpread"][arm]
            self.assertLessEqual(spread["minMs"], spread["medianMs"])
            self.assertLessEqual(spread["medianMs"], spread["maxMs"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
