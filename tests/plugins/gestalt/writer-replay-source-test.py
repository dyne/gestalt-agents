"""No unrelated source bytes enter replay manifests, including prior output."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

M = runpy.run_path(str(Path(__file__).with_name("writer-replay-source.py")))


class ScopedReplaySource(unittest.TestCase):
    def test_scoped_dirty_identity_excludes_unrelated_tracked_untracked_and_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "relevant.py").write_text("relevant original")
            (root / "unrelated.py").write_text("UNRELATED_TRACKED_PRIVATE_MARKER")
            subprocess.run(["git", "add", "--", "relevant.py", "unrelated.py"], cwd=root, check=True)
            (root / "unrelated.py").write_text("UNRELATED_TRACKED_DIRTY_MARKER")
            (root / "private.txt").write_text("UNRELATED_UNTRACKED_PRIVATE_MARKER")
            (root / "deliverable.py").write_text("relevant untracked deliverable")
            (root / "output").mkdir()
            (root / "output/source.patch").write_text("PRIOR_OUTPUT_PRIVATE_MARKER")
            scope = ["relevant.py", "deliverable.py"]
            first = M["identity"](root, scope)
            serialized = json.dumps(first)
            self.assertEqual([row["path"] for row in first["files"]], sorted(scope))
            self.assertEqual([row["path"] for row in first["files"] if not row["tracked"]], ["deliverable.py"])
            for value in ("UNRELATED", "PRIVATE_MARKER", "source.patch", "private.txt", "relevant original"):
                self.assertNotIn(value, serialized)
            (root / "private.txt").write_text("changed unrelated secret")
            (root / "unrelated.py").write_text("changed unrelated tracked secret")
            (root / "output/manifest.json").write_text("prior output")
            self.assertEqual(first, M["identity"](root, scope))
            for name in scope:
                before = M["identity"](root, scope)
                with (root / name).open("a") as stream:
                    stream.write(" relevant change")
                self.assertNotEqual(before["sha256"], M["identity"](root, scope)["sha256"])

    def test_scope_rejects_missing_escaping_or_symlink_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "source").write_text("source")
            (root / "link").symlink_to(root / "source")
            for name in ("missing", "../outside", str(root / "source"), "link"):
                with self.assertRaises(ValueError):
                    M["identity"](root, [name])

    def test_both_comparisons_inside_checkout_exclude_unrelated_and_prior_output(self):
        source = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = sorted(set(M["HANDOFF"] + M["EVENTS"]))
            for name in paths:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / name, target)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            deliverable = "tests/plugins/gestalt/writer-replay-source-test.py"
            subprocess.run(["git", "add", "--", *[name for name in paths if name != deliverable]], cwd=root, check=True)
            tracked = root / "unrelated-tracked.txt"
            tracked.write_text("original")
            subprocess.run(["git", "add", "--", tracked.name], cwd=root, check=True)
            markers = ["UNRELATED_TRACKED_REPLAY_MARKER", "UNRELATED_UNTRACKED_REPLAY_MARKER", "PRIOR_OUTPUT_REPLAY_MARKER"]
            tracked.write_text(markers[0])
            (root / "unrelated-untracked.txt").write_text(markers[1])
            prior = root / "runs/prior/source.patch"
            prior.parent.mkdir(parents=True)
            prior.write_text(markers[2])
            for script, label in (("writer-test-handoff.py", "handoff"), ("writer-event-delivery.py", "events")):
                output = root / "runs" / label
                subprocess.run([sys.executable, str(root / "tests/plugins/gestalt" / script), str(output)],
                               cwd=root, check=True, capture_output=True)
                manifest = json.loads((output / "manifest.json").read_bytes())
                self.assertIn(deliverable, [row["path"] for row in manifest["freeze"]["sourceIdentity"]["files"] if not row["tracked"]])
                self.assertFalse((output / "source.patch").exists())
                for path in output.rglob("*"):
                    if path.is_file():
                        for marker in markers:
                            self.assertNotIn(marker.encode(), path.read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
