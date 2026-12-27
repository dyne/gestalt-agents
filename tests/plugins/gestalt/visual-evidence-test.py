"""Offline visual evidence contracts, not perception or provider benchmarks."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

V = runpy.run_path(str(Path(__file__).with_name("visual-evidence.py")))


def observe(image, case, assertion):
    """Independent pixel oracle for these seeded fixtures only, never trial input."""
    region = V["crop"](image, case["assertions"][assertion])
    pixels = region[3]
    colors = {tuple(pixels[i:i + 3]) for i in range(0, len(pixels), 3)}
    if assertion == "badge-correct":
        defect = (220, 48, 48) in colors
    elif assertion == "caption-complete":
        defect = (160, 165, 170) in colors
    else:
        # Inspect the right-hand Details portion, independently of case ordering.
        x, y, w, h = case["assertions"][assertion]
        details = V["crop"](image, [x + int(w * .80), y, max(1, int(w * .17)), h])
        defect = bytes((45, 114, 190)) in details[3]
    return "defect" if defect else "pass"


class VisualEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="visual-evidence-")
        cls.directory = Path(cls.temp.name)
        cls.manifest, cls.key = V["generate"](cls.directory)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.manifest = copy.deepcopy(self.__class__.manifest)
        self.case = self.manifest["cases"][0]

    def report(self, assertion="progress-clear", original=False, result="pass"):
        return V["report_for"](self.manifest, self.case, assertion, result, original)

    def qualify(self, report, **kwargs):
        return V["qualify"](self.directory, self.manifest, report, **kwargs)

    def test_matrix_dimensions_and_labels(self):
        cases = self.manifest["cases"]
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({c["id"] for c in cases}), 24)
        self.assertEqual({tuple(c["viewport"]) for c in cases}, {(1366, 768), (1920, 1080)})
        for viewport in ((1366, 768), (1920, 1080)):
            for scale in (100, 150, 200):
                self.assertEqual(sum(tuple(c["viewport"]) == viewport and
                                     c["scaleLabelPercent"] == scale for c in cases), 4)
        self.assertIsNone(self.manifest["environment"]["nativeWindowsDpi"])

    def test_all_pixels_and_expected_results_after_retrieval(self):
        reports = []
        for case in self.manifest["cases"]:
            image = V["read_png"]((self.directory / case["original"]["path"]).read_bytes())
            for assertion in V["ASSERTIONS"]:
                observed = observe(image, case, assertion)
                self.assertEqual(observed, self.key["expected"][case["id"]][assertion])
                report = V["report_for"](self.manifest, case, assertion, observed, True)
                self.assertEqual(self.qualify(report)["result"], observed)
                reports.append(report)
        result = V["score"](self.directory, self.directory / "manifest.json",
                            self.directory / "expected-results.json", reports)
        self.assertEqual(result, dict(correct=72, escalations=0, missedDefects=0,
                                    falseAlarms=0, missing=0, duplicates=0))

    def test_every_badge_requires_retrieval_including_clean_control(self):
        controls = defects = 0
        for case in self.manifest["cases"]:
            result = self.key["expected"][case["id"]]["badge-correct"]
            controls += result == "pass"
            defects += result == "defect"
            self.assertNotIn("badge-correct", case["preview"]["assertionIds"])
            report = V["report_for"](self.manifest, case, "badge-correct", result)
            self.assertEqual(self.qualify(report)["result"], "unresolved")
            report = V["report_for"](self.manifest, case, "badge-correct", result, True)
            self.assertEqual(self.qualify(report)["result"], result)
        self.assertEqual((controls, defects), (18, 6))

    def test_covered_assertions_can_use_verified_preview(self):
        for case in self.manifest["cases"]:
            for assertion in ("progress-clear", "caption-complete"):
                report = V["report_for"](self.manifest, case, assertion,
                                        self.key["expected"][case["id"]][assertion])
                self.assertNotEqual(self.qualify(report)["result"], "unresolved")

    def test_wrong_candidate_run_attempt_and_dimensions(self):
        for field, value in (("candidate", {"sha": "b" * 40}), ("run", "stale-run"),
                             ("attempt", 0), ("viewport", [1, 1]), ("scaleLabelPercent", 75),
                             ("artifactSha256", "0" * 64), ("parentSha256", "0" * 64)):
            with self.subTest(field=field):
                report = self.report()
                report[field] = value
                self.assertEqual(self.qualify(report)["result"], "unresolved")

    def test_missing_original_never_passes_preview(self):
        path = self.directory / self.case["original"]["path"]
        data = path.read_bytes()
        try:
            path.unlink()
            self.assertEqual(self.qualify(self.report())["result"], "unresolved")
        finally:
            path.write_bytes(data)

    def test_digest_mismatch_and_changed_source_pixel(self):
        path = self.directory / self.case["original"]["path"]
        data = path.read_bytes()
        try:
            w, h, channels, pixels = V["read_png"](data)
            x, y, _, _ = self.case["preview"]["bounds"]
            pixels[(y * w + x) * channels] ^= 1
            changed = V["png"](w, h, pixels, channels)
            path.write_bytes(changed)
            self.assertEqual(self.qualify(self.report())["result"], "unresolved")
            # Even forged, internally consistent hashes cannot hide stale pixels.
            self.case["original"]["sha256"] = V["sha"](changed)
            self.case["preview"]["parentSha256"] = V["sha"](changed)
            self.assertIn("pixels", self.qualify(self.report())["reason"])
        finally:
            path.write_bytes(data)

    def test_wrong_crop_bounds_and_coverage(self):
        self.case["preview"]["bounds"][0] += 1
        self.assertEqual(self.qualify(self.report())["result"], "unresolved")
        self.setUp()
        self.case["preview"]["assertionIds"].append("badge-correct")
        self.assertEqual(self.qualify(self.report())["result"], "unresolved")

    def test_stale_crop_and_false_dimensions(self):
        self.case["preview"]["parentSha256"] = "0" * 64
        self.assertIn("stale", self.qualify(self.report())["reason"])
        self.setUp()
        self.case["preview"]["dimensions"][0] += 1
        self.assertIn("dimensions", self.qualify(self.report())["reason"])

    def test_source_candidate_and_key_binding(self):
        with tempfile.TemporaryDirectory(prefix="visual-candidate-") as temp:
            path = Path(temp)
            candidate = {"sha": "b" * 40, "diffDigest": "c" * 64}
            manifest, _ = V["generate"](path, candidate=candidate, run="matched-trial")
            self.assertEqual(manifest["candidate"], candidate)
            self.assertEqual(manifest["run"], "matched-trial")
            # A key for a prior candidate never scores the new candidate.
            with self.assertRaisesRegex(ValueError, "another manifest"):
                V["score"](path, path / "manifest.json", self.directory / "expected-results.json", [])

    def test_explicit_original_subtle_critical_and_ambiguity(self):
        for condition in ("require_original", "subtle", "critical", "ambiguous"):
            with self.subTest(condition=condition):
                self.assertEqual(self.qualify(self.report(), **{condition: True})["result"], "unresolved")
                result = self.qualify(self.report(original=True), **{condition: True})["result"]
                self.assertEqual(result, "unresolved" if condition == "ambiguous" else "pass")

    def test_relocation_uses_pixels_and_coordinates_not_case_id(self):
        for state in range(4):
            for quadrant in (0, 3):
                image, bounds, regions = V["scene"](1366, 768, state, quadrant)
                case = {"assertions": regions}
                for n, assertion in enumerate(V["ASSERTIONS"], 1):
                    self.assertEqual(observe(image, case, assertion), "defect" if state == n else "pass")
                self.assertFalse(V["contains"](bounds, regions["badge-correct"]))

    def test_reuse_identity_assertion_and_provenance(self):
        report = self.report()
        self.assertTrue(V["reusable"](report, copy.deepcopy(report)))
        for field in report:
            changed = copy.deepcopy(report)
            changed[field] = None
            self.assertFalse(V["reusable"](report, changed))
        # A changed badge assertion does not invalidate an identical progress one.
        changed_assertion = self.report("badge-correct")
        self.assertFalse(V["reusable"](report, changed_assertion))
        self.assertTrue(V["reusable"](report, self.report()))

    def test_utf8_budget_and_malformed_report(self):
        report = self.report()
        self.assertLessEqual(len(V["encoded"](report)), 2048)
        report["notes"] = "✓" * 900
        self.assertEqual(self.qualify(report)["result"], "unresolved")
        self.assertEqual(self.qualify({})["result"], "unresolved")

    def test_scorer_counts_misses_false_alarms_missing_and_duplicates(self):
        reports = []
        for case in self.manifest["cases"]:
            result = self.key["expected"][case["id"]]["progress-clear"]
            reports.append(V["report_for"](self.manifest, case, "progress-clear",
                                          "pass" if result == "defect" else "defect", True))
        result = V["score"](self.directory, self.directory / "manifest.json",
                            self.directory / "expected-results.json", reports + reports[:1])
        self.assertEqual((result["missedDefects"], result["falseAlarms"], result["missing"],
                          result["duplicates"]), (6, 18, 48, 1))

    def test_reproducibility_and_separate_key(self):
        with tempfile.TemporaryDirectory(prefix="visual-repeat-") as temp:
            V["generate"](Path(temp))
            for path in self.directory.iterdir():
                self.assertEqual(path.read_bytes(), (Path(temp) / path.name).read_bytes())
        public = (self.directory / "manifest.json").read_text()
        self.assertNotIn('"expected"', public)
        self.assertNotIn('"defect"', public)
        self.assertEqual(self.key["manifestSha256"], V["sha"](public.encode()))
        fixtures = Path(__file__).with_name("fixtures")
        for generated, committed in (("manifest.json", "manifest"),
                                     ("expected-results.json", "expected-results")):
            self.assertEqual((self.directory / generated).read_bytes(),
                             (fixtures / f"visual-evidence-v1-{committed}.json").read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
