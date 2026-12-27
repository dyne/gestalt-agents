#!/usr/bin/env bash
set -euo pipefail
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
python3 "$root/tests/plugins/gestalt/evidence-contract.py"
python3 "$root/tests/plugins/gestalt/visual-evidence-test.py"
python3 "$root/tests/plugins/gestalt/visual-comparison-test.py"
