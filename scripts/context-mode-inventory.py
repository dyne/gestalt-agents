#!/usr/bin/env python3
"""Compare the release ZIP with the local fork, or fingerprint a version-only update."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import zipfile


def fail_walk(error):
    raise error


def fingerprint(data, executable):
    return (bool(executable), hashlib.sha256(data).hexdigest())


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "plugins/context-mode")
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--archive", type=Path)
mode.add_argument("--source-digest", action="store_true")
args = parser.parse_args()
source = args.source
if source.is_symlink() or not source.is_dir():
    sys.exit("expected a local context-mode source directory")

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
for directory, names, files in os.walk(source, followlinks=False, onerror=fail_walk):
    names[:] = [
        name for name in names
        if name not in {"node_modules", "build"}
        and not name.startswith(".context-mode-prepare")
    ]
    for name in names:
        if Path(directory, name).is_symlink():
            sys.exit(f"unexpected directory symlink: {name}")
    for name in files:
        path = Path(directory, name)
        relative = path.relative_to(source).as_posix()
        if relative in generated or relative == ".context-mode-prepared.json":
            continue
        metadata = path.lstat()
        if not stat.S_ISREG(metadata.st_mode):
            sys.exit(f"non-regular source path: {relative}")
        data = path.read_bytes()
        if args.source_digest and relative in {".codex-plugin/plugin.json", "package.json"}:
            manifest = json.loads(data)
            del manifest["version"]
            data = json.dumps(manifest, sort_keys=True).encode()
        actual[relative] = fingerprint(data, metadata.st_mode & stat.S_IXUSR)
if args.source_digest:
    print(hashlib.sha256(json.dumps(actual, sort_keys=True).encode()).hexdigest())
    sys.exit(0)

prefix = "plugins/context-mode/"
delivered = {}
with zipfile.ZipFile(args.archive) as archive:
    for entry in archive.infolist():
        if not entry.filename.startswith(prefix) or entry.is_dir():
            continue
        name = entry.filename[len(prefix):]
        bits = entry.external_attr >> 16
        if name in delivered or stat.S_IFMT(bits) not in (0, stat.S_IFREG):
            sys.exit(f"invalid or duplicate ZIP entry: {name}")
        delivered[name] = fingerprint(archive.read(entry), bits & stat.S_IXUSR)

differences = sorted(name for name in actual.keys() | delivered.keys() if actual.get(name) != delivered.get(name))
if not actual or differences:
    sys.exit(f"context-mode archive differs from source: {differences[:8]}")
print(f"Verified {len(actual)} context-mode files and executable modes")
