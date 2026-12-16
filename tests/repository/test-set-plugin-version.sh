#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
updater="$root/scripts/set-plugin-version.py"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/set-plugin-version-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM

make_repository() {
  repository=$1
  mkdir -p "$repository/plugins/alpha/.codex-plugin" "$repository/plugins/beta/.codex-plugin"
  printf '{"name":"alpha","version":"9.8.7","extra":{"kept":true}}\n' \
    >"$repository/plugins/alpha/.codex-plugin/plugin.json"
  printf '{"name":"beta","version":"1.2.3","skills":"./skills/"}\n' \
    >"$repository/plugins/beta/.codex-plugin/plugin.json"
}

repository="$tmp/success"
make_repository "$repository"
output=$(python3 "$updater" 2.4.6 "$repository")
case $output in
  *plugins/alpha/.codex-plugin/plugin.json*plugins/beta/.codex-plugin/plugin.json*version=2.4.6*) ;;
  *) printf 'unexpected updater output: %s\n' "$output" >&2; exit 1 ;;
esac
python3 - "$repository" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
alpha = json.loads((root / "plugins/alpha/.codex-plugin/plugin.json").read_text())
beta = json.loads((root / "plugins/beta/.codex-plugin/plugin.json").read_text())
assert alpha == {"name": "alpha", "version": "2.4.6", "extra": {"kept": True}}
assert beta == {"name": "beta", "version": "2.4.6", "skills": "./skills/"}
assert all(
    path.read_bytes().endswith(b"\n")
    for path in root.glob("plugins/*/.codex-plugin/plugin.json")
)
PY

release_repository="$tmp/release-layout"
mkdir -p \
  "$release_repository/plugins/gestalt/.codex-plugin" \
  "$release_repository/plugins/context-mode/.codex-plugin"
printf '{"name":"gestalt","version":"0.12.3"}\n' \
  >"$release_repository/plugins/gestalt/.codex-plugin/plugin.json"
printf '{"name":"context-mode","version":"1.0.169-dyne.3"}\n' \
  >"$release_repository/plugins/context-mode/.codex-plugin/plugin.json"
printf '{"name":"context-mode","version":"1.0.169-dyne.3","private":true}\n' \
  >"$release_repository/plugins/context-mode/package.json"
cp "$root/plugins/context-mode/UPSTREAM.md" "$release_repository/plugins/context-mode/"
release_digest() {
  python3 "$root/scripts/context-mode-inventory.py" --source "$release_repository/plugins/context-mode" --source-digest
}

original_digest=$(release_digest)
release_output=$(python3 "$updater" 2.4.6 "$release_repository")
updated_digest=$(release_digest)
test -n "$original_digest"
test "$updated_digest" = "$original_digest"
cmp "$root/plugins/context-mode/UPSTREAM.md" "$release_repository/plugins/context-mode/UPSTREAM.md"
case $release_output in
  *plugins/gestalt/.codex-plugin/plugin.json*plugins/context-mode/.codex-plugin/plugin.json*plugins/context-mode/package.json*version=2.4.6*) ;;
  *) printf 'unexpected release-layout output: %s\n' "$release_output" >&2; exit 1 ;;
esac
python3 - "$release_repository" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
context = root / "plugins/context-mode"
for path in (
    root / "plugins/gestalt/.codex-plugin/plugin.json",
    context / ".codex-plugin/plugin.json",
    context / "package.json",
):
    assert json.loads(path.read_text())["version"] == "2.4.6", path
# An unrelated field must change the normalized fingerprint.
package = context / "package.json"
package.write_text(json.dumps({**json.loads(package.read_text()), "private": False}))
PY
changed_digest=$(release_digest)
test "$changed_digest" != "$original_digest"

for invalid in v1.2.3 1.2 01.2.3 1.2.3-rc.1; do
  if python3 "$updater" "$invalid" "$repository" >"$tmp/out" 2>"$tmp/err"; then
    printf 'invalid version unexpectedly succeeded: %s\n' "$invalid" >&2
    exit 1
  fi
done

repository="$tmp/malformed"
make_repository "$repository"
printf '{broken\n' >"$repository/plugins/beta/.codex-plugin/plugin.json"
before=$(sha256sum "$repository/plugins/alpha/.codex-plugin/plugin.json")
if python3 "$updater" 3.0.0 "$repository" >"$tmp/out" 2>"$tmp/err"; then
  printf 'malformed manifest unexpectedly succeeded\n' >&2
  exit 1
fi
test "$(sha256sum "$repository/plugins/alpha/.codex-plugin/plugin.json")" = "$before"

repository="$tmp/missing-version"
make_repository "$repository"
printf '{"name":"beta"}\n' >"$repository/plugins/beta/.codex-plugin/plugin.json"
before=$(sha256sum "$repository/plugins/alpha/.codex-plugin/plugin.json")
if python3 "$updater" 3.0.0 "$repository" >"$tmp/out" 2>"$tmp/err"; then
  printf 'missing version unexpectedly succeeded\n' >&2
  exit 1
fi
test "$(sha256sum "$repository/plugins/alpha/.codex-plugin/plugin.json")" = "$before"

mkdir "$tmp/empty"
if python3 "$updater" 3.0.0 "$tmp/empty" >"$tmp/out" 2>"$tmp/err"; then
  printf 'empty manifest set unexpectedly succeeded\n' >&2
  exit 1
fi

printf 'plugin version updater is valid\n'
