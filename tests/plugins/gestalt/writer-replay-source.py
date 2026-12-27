"""Scoped replay provenance; whole-candidate evidence belongs to the task owner."""
import hashlib
import json
from pathlib import Path
import stat
import subprocess

COMMON = (
    "tests/plugins/gestalt/writer-replay-source.py",
    "tests/plugins/gestalt/writer-replay-source-test.py",
    "tests/plugins/gestalt/test-evidence-contract.sh",
    "tests/plugins/gestalt/instruction-contract.py",
    "tests/plugins/gestalt/fixtures/org-plan-instruction-scenarios.json",
    "plugins/gestalt/skills/org-plan/references/supervised-execution.md",
    "plugins/gestalt/skills/org-plan/references/codex-goal.md",
    "plugins/gestalt/skills/org-plan/references/evidence-report.md",
)
HANDOFF = COMMON + tuple("tests/plugins/gestalt/" + name for name in (
    "writer-test-handoff.py", "writer-test-handoff-test.py", "visual-evidence.py", "visual-evidence-test.py")) + (
    "plugins/gestalt/skills/org-plan/references/writer-tests.md",)
EVENTS = COMMON + tuple("tests/plugins/gestalt/" + name for name in (
    "writer-event-delivery.py", "writer-event-delivery-test.py",
    "fixtures/writer-event-sequence.json", "fixtures/writer-event-expected.json")) + (
    "plugins/gestalt/skills/org-plan/references/writer-events.md",)


def identity(root, relative_paths):
    root = Path(root).resolve()
    names = sorted(set(relative_paths))
    if not names:
        raise ValueError("explicit replay inputs required")
    for name in names:
        relative = Path(name)
        path = root / relative
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("source input escapes scope")
        if any(part.is_symlink() for part in (path, *path.parents)) or not path.is_file():
            raise ValueError("source input must be an available confined regular file")
    tracked = set(filter(None, subprocess.check_output(
        ["git", "ls-files", "--cached", "-z", "--", *names], cwd=root).decode().split("\0")))
    files = [{"path": name, "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest(),
              "bytes": (root / name).stat().st_size, "mode": stat.S_IMODE((root / name).stat().st_mode),
              "tracked": name in tracked} for name in names]
    data = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {"schemaVersion": 1, "sha256": hashlib.sha256(data).hexdigest(), "files": files,
            "scope": "Explicit replay inputs only; hashes include relevant dirty/untracked files. No raw source or diff copied."}


def historical_settings():
    return {"modelLabel": "gpt-6.1-sol", "effortLabel": "medium",
            "provenance": "Historical scenario labels from the authored plan; not observed runtime settings."}
