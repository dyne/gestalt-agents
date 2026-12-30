#!/usr/bin/env bash
set -euo pipefail
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
python3 "$root/tests/plugins/gestalt/account-routing-contract.py"
node --test "$root/tests/plugins/gestalt/github-app-commit.mjs"
