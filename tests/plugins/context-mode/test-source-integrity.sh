#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
source="$root/plugins/context-mode"
inventory="$root/scripts/context-mode-inventory.py"
for value in https://github.com/mksglu/context-mode codex-hardening 4b1348d4bba530d26cfc73181a0c2f263923e334 v1.0.169-56-g4b1348d Elastic-2.0; do
  grep -Fq "$value" "$source/UPSTREAM.md"
done
test -s "$source/LICENSE"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/context-mode-source-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
# Compare staged source with the worktree without copying dependencies or bundles.
git -C "$root" archive --format=zip --output="$tmp/source.zip" "$(git -C "$root" write-tree)" -- plugins/context-mode
python3 "$inventory" --archive "$tmp/source.zip"

mkdir "$tmp/source"
cp "$source/LICENSE" "$tmp/source/"
python3 - "$tmp" <<'PY'
import sys
import zipfile
from pathlib import Path

root = Path(sys.argv[1])
with zipfile.ZipFile(root / "test.zip", "w") as archive:
    archive.write(root / "source/LICENSE", "plugins/context-mode/LICENSE")
PY
check() {
  python3 "$inventory" --source "$tmp/source" --archive "$tmp/test.zip"
}
chmod 600 "$tmp/source/LICENSE"
check
expect_failure() {
  if check >"$tmp/out" 2>"$tmp/err"; then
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
