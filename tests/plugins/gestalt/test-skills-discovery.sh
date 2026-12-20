#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/agent-plugins-skills-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/repository/plugins"
python3 - "$root" "$tmp/repository" <<'PY'
from pathlib import Path
import shutil
import subprocess
import sys

source, target = map(Path, sys.argv[1:])
paths = subprocess.check_output(["git", "-C", str(source), "ls-files", "--cached",
                                 "--others", "--exclude-standard", "-z", "--", "plugins/gestalt"])
for name in filter(None, paths.decode().split("\0")):
    path = source / name
    if path.is_file():
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination, follow_symlinks=False)
PY

python3 - "$tmp/repository/plugins/gestalt/skills" <<'PY'
from pathlib import Path
import re
import sys

skills = Path(sys.argv[1])
assert not (skills / "xerj").exists(), "retired skill must not be distributed"
# Check relative links across the complete clean skill distribution. Fenced
# code examples can contain regular expressions rather than Markdown links.
for entry in skills.rglob("*.md"):
    prose = re.sub(r"^```.*?^```[^\n]*$", "", entry.read_text(), flags=re.MULTILINE | re.DOTALL)
    for target in re.findall(r"\]\(([^)]+)\)", prose):
        if "://" not in target:
            relative = target.split("#", 1)[0]
            destination = entry.parent / relative if relative else entry
            assert destination.is_file(), (entry, target)
# New conditional instructions must resolve in the distributable tree as well
# as the working checkout. Discovery must not depend on development fixtures.
for entry in [skills / "org-plan/SKILL.md", skills / "context-mode/SKILL.md",
              skills / "ctx-search/SKILL.md",
              skills / "playwright/SKILL.md",
              skills / "playwright/references/lifecycle.md",
              skills / "org-plan/references/plan-format.md",
              skills / "org-plan/references/supervised-execution.md"]:
    for target in re.findall(r"\]\(([^)]+)\)", entry.read_text()):
        if "://" not in target:
            relative = target.split("#", 1)[0]
            destination = entry.parent / relative if relative else entry
            assert destination.is_file(), (entry, target)
PY

test "$(sed -n 's/^  allow_implicit_invocation: //p' "$tmp/repository/plugins/gestalt/skills/org-plan/agents/openai.yaml")" = true
test "$(sed -n 's/^  allow_implicit_invocation: //p' "$tmp/repository/plugins/gestalt/skills/self-debug/agents/openai.yaml")" = true

output=$(NO_COLOR=1 npx --yes skills@1.5.18 add "$tmp/repository" --list 2>&1)

python3 - "$output" <<'PY'
import collections
import re
import sys

expected = {
    "coding",
    "security",
    "scripting",
    "context-mode",
    "ctx-doctor",
    "ctx-index",
    "ctx-insight",
    "ctx-purge",
    "ctx-search",
    "ctx-stats",
    "ctx-upgrade",
    "development-testing",
    "org-plan",
    "self-debug",
    "systematic-debugging",
    "verification-before-completion",
    "writing-skills",
    "serena",
    "playwright",
}
clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", sys.argv[1])
# skills uses either Unicode box drawing or an ASCII pipe depending on terminal
# capabilities even with NO_COLOR. Both are presentation-only variants.
names = re.findall(r"^[│|]    ([a-z0-9][a-z0-9-]*)$", clean, re.MULTILINE)
counts = collections.Counter(names)
assert set(names) == expected, f"unexpected discovered skills: {names}"
assert all(count == 1 for count in counts.values()), (
    f"duplicate discovered skills: {counts}"
)
PY

printf 'npx skills discovers all Gestalt-provided skills\n'

# Exercise actual project installs without touching the invoking user's skill directory.
selected=(coding verification-before-completion development-testing systematic-debugging
          self-debug ctx-search context-mode org-plan serena)
args=()
for skill in "${selected[@]}"; do args+=(--skill "$skill"); done
mkdir -p "$tmp/project" "$tmp/home"
(
  cd "$tmp/project"
  export HOME="$tmp/home" CODEX_HOME="$tmp/home/codex" DISABLE_TELEMETRY=1
  NO_COLOR=1 npx --yes skills@1.5.18 add "$tmp/repository" -a codex -y "${args[@]}" >/dev/null
)

python3 - "$tmp/project/.agents/skills" "$tmp/repository/plugins/gestalt/skills" "${selected[@]}" <<'PY'
from pathlib import Path
import re
import sys

installed, source = map(Path, sys.argv[1:3])
names = {p.name for p in installed.iterdir() if p.is_dir()}
assert names == set(sys.argv[3:]), names
goal = Path("org-plan/references/codex-goal.md")
assert (installed / goal).read_bytes() == (source / goal).read_bytes()
for entry in source.glob("*/SKILL.md"):
    targets = re.findall(r"\]\((\.\./[^)]+)\)", entry.read_text())
    if targets:
        assert entry.parent.name in names, f"declare companions for {entry.parent.name}"
    if entry.parent.name not in names:
        continue
    copy = installed / entry.parent.name / "SKILL.md"
    assert copy.read_bytes() == entry.read_bytes(), entry.name
    for target in targets:
        path = (copy.parent / target.split("#", 1)[0]).resolve()
        assert path.is_relative_to(installed.resolve()) and path.is_file(), (entry, target)
PY
printf 'Selected skills and their linked companion files are installed together\n'
