"""Deterministic qualification, not host/runtime or model behavior tests."""
import copy
from pathlib import Path
import runpy
import tempfile
import unittest

M = runpy.run_path(str(Path(__file__).with_name("writer-test-handoff.py")))
Handoff, candidate, result = M["Handoff"], M["candidate"], M["result"]


class WriterTestHandoff(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "state.json"
        self.actor = Handoff(self.path)

    def start(self):
        return self.actor.request(candidate(), "request-1")

    def settle(self, run, state="passed"):
        self.actor.complete(run, result(self.actor, run, state))
        return self.actor.settle(run, candidate())

    def test_paired_pixel_trials_with_all_counts_and_spread(self):
        manifest = M["comparison"](Path(self.directory.name) / "comparison")
        self.assertEqual(len(manifest["pairs"]), 4)
        self.assertEqual([x["failures"] for x in manifest["trials"]],
                         [[], ["progress-clear:pixel-defect"], [], [], []])
        for index, pair in enumerate(manifest["pairs"]):
            self.assertEqual(pair["armOrder"], ["previous", "event"] if index % 2 == 0 else ["event", "previous"])
            previous, event = pair["arms"]["previous"], pair["arms"]["event"]
            self.assertEqual(previous["deliveries"], event["deliveries"])
            self.assertEqual([x["outcome"] for x in event["deliveries"]], ["passed", "failed", "passed", "unresolved", "unresolved"])
            for arm, expected_status in ((previous, 25), (event, 0)):
                self.assertEqual((arm["missedActions"], arm["duplicateActions"]), (0, 0))
                self.assertEqual(arm["counts"]["writer"], {"requests": 10, "status": expected_status})
                self.assertEqual(arm["counts"]["root"], {"requests": 5, "status": expected_status})
        for spread in manifest["spread"].values():
            self.assertLessEqual(spread["minMs"], spread["medianMs"])
            self.assertLessEqual(spread["medianMs"], spread["maxMs"])
        self.assertTrue(all(value is None for value in manifest["unknowns"].values()))
        self.assertIsNone(manifest["freeze"]["runtimeSettings"])
        self.assertIsNone(manifest["freeze"]["executionAuthorization"])
        self.assertIn("Historical scenario", manifest["freeze"]["historicalScenarioSettings"]["provenance"])
        self.assertFalse((Path(self.directory.name) / "comparison/source.patch").exists())
        self.assertEqual({row["path"] for row in manifest["freeze"]["sourceIdentity"]["files"]}, set(M["SOURCE"]["HANDOFF"]))

    def test_slow_pass_keeps_checkout_idle(self):
        run = self.start()
        for _ in range(50):
            self.actor.tick()
            self.assertTrue(Handoff(self.path).state["idle"])
        self.assertEqual(self.settle(run)["outcome"], "passed")
        self.assertFalse(self.actor.state["idle"])

    def test_full_failure_payload_and_original_observation(self):
        run = self.start()
        delivery = self.settle(run, "failed")
        self.assertEqual(delivery["writer"], "l3")
        self.assertEqual(delivery["failures"], ["check:seeded"])
        self.assertEqual(delivery["initialCandidate"], candidate())
        self.assertEqual(delivery["finalCandidate"], candidate())
        self.assertEqual(delivery["exitCode"], 1)
        self.assertEqual(delivery["counts"], {"passed": 2, "failed": 1, "skipped": 0, "total": 3})
        self.assertEqual(delivery["coverage"], list(M["ASSERTIONS"]))
        self.assertEqual(delivery["observedAt"], "2026-01-01T00:00:00Z")
        self.assertEqual(set(delivery["evidence"]), {"path", "sha256", "expiresAt"})
        self.assertFalse(delivery["gateEligible"])

    def test_duplicate_reconnect_and_request_scope(self):
        run = self.start()
        restored = Handoff(self.path)
        self.assertEqual(restored.request(candidate(), "request-1"), run)
        self.assertEqual(restored.state["counts"]["root"]["requests"], 1)
        for kwargs in ({"identity": candidate("different")}, {"suite": "other"},
                       {"environment": "other"}, {"assertions": ["other"]}):
            packet = {"identity": candidate(), "request_id": "request-1", **kwargs}
            with self.assertRaises(ValueError):
                restored.request(**packet)
        restored.complete(run, result(restored, run))
        restored = Handoff(self.path)
        self.assertIsNotNone(restored.settle(run, candidate()))
        self.assertIsNone(restored.settle(run, candidate()))

    def test_cancelled_retry_requires_reconciled_explicit_new_request(self):
        run = self.start()
        with self.assertRaises(ValueError):
            self.actor.reconcile(run)
        with self.assertRaises(ValueError):
            self.actor.request(candidate("changed"), "request-2")
        self.assertEqual(self.settle(run, "cancelled")["outcome"], "unresolved")
        self.assertEqual(self.actor.request(candidate(), "request-1"), run)
        self.assertIsNone(self.actor.state["active"])
        with self.assertRaises(ValueError):
            self.actor.request(candidate(), "request-2")
        self.actor.reconcile(run, confirmed=True)
        fresh = self.actor.request(candidate(), "request-2")
        self.assertNotEqual(run, fresh)
        self.assertEqual(self.actor.state["active"], fresh)
        self.assertEqual(self.actor.state["counts"]["root"]["requests"], 2)

    def test_terminal_events_immutable_before_and_after_settlement(self):
        run = self.start()
        failure = result(self.actor, run, "failed")
        self.actor.complete(run, failure)
        success = copy.deepcopy(failure)
        success.update(state="passed", exitCode=0, failures=[], counts={"passed": 3, "failed": 0, "skipped": 0, "total": 3})
        for settled in (False, True):
            if settled:
                self.actor.settle(run, candidate())
            self.actor = Handoff(self.path)
            self.assertFalse(self.actor.complete(run, failure))
            with self.assertRaises(ValueError):
                self.actor.complete(run, success)
            self.assertEqual(Handoff(self.path).state["runs"][run]["result"], failure)

    def test_stale_and_foreign_completion_cannot_settle_current_request(self):
        run = self.start()
        self.assertFalse(self.actor.complete("foreign", result(self.actor, run)))
        for key, value in (("runId", "other"), ("requestId", "other"), ("attempt", 99)):
            stale = result(self.actor, run)
            stale[key] = value
            self.assertFalse(self.actor.complete(run, stale))
            self.assertIsNone(self.actor.settle(run, candidate()))
        self.actor.complete(run, result(self.actor, run))
        self.assertEqual(self.actor.settle(run, candidate("changed"))["outcome"], "unresolved")

    def test_conflict_after_pass_blocks_reuse_and_artifact_substitution(self):
        run = self.start()
        passed = result(self.actor, run)
        self.actor.complete(run, passed)
        self.actor.settle(run, candidate())
        failed = copy.deepcopy(passed)
        failed["state"] = "failed"
        with self.assertRaises(ValueError):
            self.actor.complete(run, failed)
        self.assertIsNone(Handoff(self.path).reuse(run, candidate()))
        actor = Handoff(Path(self.directory.name) / "other.json")
        other = actor.request(candidate(), "other-request")
        substituted = copy.deepcopy(passed)
        substituted["requestId"] = "other-request"
        actor.complete(other, substituted)
        self.assertEqual(actor.settle(other, candidate())["outcome"], "unresolved")

    def test_invalid_result_never_exposes_usable_evidence(self):
        changes = [("state", x) for x in ("cancelled", "interrupted", "outputLimit", "invalidated", "timedOut")]
        changes += [("counts", None), ("counts", {"passed": 0, "failed": 0, "skipped": 3, "total": 3}),
                    ("counts", {"passed": 3, "failed": 0, "skipped": 0, "total": 4}),
                    ("counts", {"passed": True, "failed": 0, "skipped": 0, "total": 1}),
                    ("coverage", []), ("finalCandidate", candidate("changed")), ("suite", "wrong"),
                    ("environment", "wrong"), ("exitCode", None), ("exitCode", 1), ("observedAt", None),
                    ("observedAt", "future"), ("failures", None), ("evidence", None), ("evidence", {})]
        for index, (field, value) in enumerate(changes):
            with self.subTest(field=field, value=value):
                actor = Handoff(Path(self.directory.name) / f"invalid-{index}.json")
                run = actor.request(candidate(), "request-1")
                outcome = result(actor, run)
                outcome[field] = value
                actor.complete(run, outcome)
                delivery = actor.settle(run, candidate())
                self.assertEqual(delivery["outcome"], "unresolved")
                self.assertFalse(delivery["gateEligible"])
                self.assertIsNone(delivery["evidence"])

    def test_reuse_revalidates_current_scope_expiry_and_artifact_bytes(self):
        run = self.start()
        delivery = self.settle(run)
        self.assertEqual(self.actor.reuse(run, candidate()), delivery)
        self.assertEqual(self.actor.state["counts"]["root"]["requests"], 1)
        for kwargs in ({"identity": candidate("changed")}, {"suite": "other"}, {"environment": "other"},
                       {"assertions": ["other"]}, {"now": "2026-02-02T00:00:00Z"}):
            self.assertIsNone(self.actor.reuse(run, **{"identity": candidate(), **kwargs}))
        path = self.path.parent / delivery["evidence"]["path"]
        content = path.read_bytes()
        path.write_bytes(content + b"changed")
        self.assertIsNone(self.actor.reuse(run, candidate()))
        path.unlink()
        self.assertIsNone(self.actor.reuse(run, candidate()))
        outside = self.path.parent / "outside.json"
        outside.write_bytes(content)
        path.symlink_to(outside)
        self.assertIsNone(self.actor.reuse(run, candidate()))

    def test_artifact_scope_and_expiry_at_first_settlement(self):
        for index, (field, value) in enumerate((("path", "../foreign.json"), ("path", "/etc/passwd"),
                                               ("path", None), ("sha256", "wrong"), ("expiresAt", M["NOW"]),
                                               ("expiresAt", "invalid"))):
            actor = Handoff(Path(self.directory.name) / f"artifact-{index}.json")
            run = actor.request(candidate(), "request-1")
            outcome = result(actor, run)
            outcome["evidence"][field] = value
            actor.complete(run, outcome)
            self.assertIsNone(actor.settle(run, candidate())["evidence"])

    def test_per_attempt_fallback_persists_across_reconnect_and_resets(self):
        run = self.start()
        for wake in range(1, 4):
            self.actor.fallback(run, wake)
            self.actor = Handoff(self.path)
            with self.assertRaises(ValueError):
                self.actor.fallback(run, wake)
        with self.assertRaises(ValueError):
            self.actor.fallback(run, 4)
        self.assertEqual(self.actor.state["counts"]["root"]["status"], 3)
        self.assertEqual(self.actor.state["counts"]["writer"]["status"], 0)
        self.settle(run, "cancelled")
        self.actor.reconcile(run, confirmed=True)
        fresh = self.actor.request(candidate(), "request-2")
        self.actor.fallback(fresh, 1)
        self.assertEqual(Handoff(self.path).state["runs"][fresh]["fallbackWake"], 1)
        with self.assertRaises(ValueError):
            self.actor.fallback(run, 1)

    def test_active_driver_wait_fences(self):
        self.assertEqual(self.actor.wait("autopilot", True), "yield")
        for driver, accepted, available in (("autopilot", False, True), ("goal", True, True),
                                             ("autopilot", True, False)):
            self.assertEqual(self.actor.wait(driver, accepted, available), "sameTurn")


if __name__ == "__main__":
    unittest.main(verbosity=2)
