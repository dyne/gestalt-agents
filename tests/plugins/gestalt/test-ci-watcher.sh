#!/usr/bin/env bash
set -euo pipefail
node --test "$(dirname "$0")/ci-watcher.mjs"
