#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
source=${CONTEXT_MODE_DIR:-"$root/plugins/context-mode"}
fixture=${FIXTURE:-"$root/tests/plugins/context-mode/fixtures/context-mode.sha256"}
provenance="$source/UPSTREAM.md"

python3 - "$source" "$fixture" "$provenance" "${1:-}" <<'PY'
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

source, fixture, provenance = map(Path, sys.argv[1:4])
pin = "4b1348d4bba530d26cfc73181a0c2f263923e334"
assert source.is_dir(), f"missing source: {source}"
assert fixture.is_file(), f"missing checksum fixture: {fixture}"
assert provenance.is_file(), f"missing provenance: {provenance}"
record = provenance.read_text()
for value in ("https://github.com/mksglu/context-mode", "codex-hardening", pin, "v1.0.169-56-g4b1348d", "Elastic-2.0"):
    assert value in record, f"missing provenance value: {value}"

expected = {}
for line in fixture.read_text().splitlines():
    mode, remainder = line.split(" ", 1)
    digest, relative = remainder.split("  ", 1)
    assert mode in {"0644", "0755"}, f"non-portable Git mode in checksum fixture: {relative}: {mode}"
    assert relative not in expected, f"duplicate checksum entry: {relative}"
    expected[relative] = (int(mode, 8), digest)

actual = {}
generated = {
    "server.bundle.mjs",
    "cli.bundle.mjs",
    "hooks/security.bundle.mjs",
    "hooks/session-db.bundle.mjs",
    "hooks/session-extract.bundle.mjs",
    "hooks/session-attribution.bundle.mjs",
    "hooks/session-snapshot.bundle.mjs",
    "hooks/codex-usage.bundle.mjs",
}
for directory, names, files in os.walk(source, followlinks=False):
    names[:] = [
        name for name in names
        if name not in {"node_modules", "build"}
        and not name.startswith(".context-mode-prepare")
    ]
    for name in names:
        assert not Path(directory, name).is_symlink(), f"unexpected directory symlink: {name}"
    for name in files:
        path = Path(directory, name)
        relative = path.relative_to(source).as_posix()
        if relative in generated or relative == ".context-mode-prepared.json":
            continue
        metadata = path.lstat()
        assert not stat.S_ISLNK(metadata.st_mode), f"context-mode symlink is forbidden: {relative}"
        assert stat.S_ISREG(metadata.st_mode), f"non-regular source path: {relative}"
        # Git preserves executable status, not local umask/group-write bits.
        mode = 0o755 if metadata.st_mode & stat.S_IXUSR else 0o644
        actual[relative] = (mode, hashlib.sha256(path.read_bytes()).hexdigest())

assert actual == expected, (
    f"source differs from checksum: missing={sorted(expected.keys() - actual.keys())[:5]}, "
    f"extra={sorted(actual.keys() - expected.keys())[:5]}, "
    f"changed={[key for key in actual.keys() & expected.keys() if actual[key] != expected[key]][:5]}"
)
if sys.argv[4] == "--source-digest":
    # The release writer updates only these two top-level version fields.
    for name in (".codex-plugin/plugin.json", "package.json"):
        manifest = json.loads((source / name).read_bytes())
        del manifest["version"]
        normalized = json.dumps(manifest, sort_keys=True).encode()
        actual[name] = (actual[name][0], hashlib.sha256(normalized).hexdigest())
    print(hashlib.sha256(json.dumps(actual, sort_keys=True).encode()).hexdigest())
else:
    print("context-mode source integrity is valid")
PY

if [[ ${1:-} == --source-digest || ${TEST_DRIFT_CASE:-0} == 1 ]]; then exit 0; fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/context-mode-source-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
cp -a "$source" "$tmp/source"

# A different checkout umask must not change the portable Git identity.
chmod 600 "$tmp/source/LICENSE"
TEST_DRIFT_CASE=1 CONTEXT_MODE_DIR="$tmp/source" "$0"

expect_failure() {
  if TEST_DRIFT_CASE=1 CONTEXT_MODE_DIR="$tmp/source" "$0" >"$tmp/out" 2>"$tmp/err"; then
    printf 'integrity test unexpectedly accepted: %s\n' "$1" >&2
    exit 1
  fi
}

rm "$tmp/source/LICENSE"
expect_failure deleted-file
cp "$source/LICENSE" "$tmp/source/LICENSE"
printf 'unexpected\n' >"$tmp/source/added-file"
expect_failure added-file
rm "$tmp/source/added-file"
printf 'changed\n' >>"$tmp/source/LICENSE"
expect_failure changed-content
cp "$source/LICENSE" "$tmp/source/LICENSE"
chmod 755 "$tmp/source/LICENSE"
expect_failure changed-mode
rm "$tmp/source/LICENSE"
ln -s package.json "$tmp/source/LICENSE"
expect_failure symlink
rm "$tmp/source/LICENSE"
cp "$source/LICENSE" "$tmp/source/LICENSE"
ln -s . "$tmp/source/linked-directory"
expect_failure directory-symlink

printf 'context-mode source drift checks are valid\n'
