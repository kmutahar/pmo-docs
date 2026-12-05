#!/usr/bin/env bash
# The test suite, one process per test file, in parallel: same tests as `python3 -m unittest discover tests`, several times faster.
# Run: bash dev/test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
ls tests/test_*.py | sed 's/\.py$//; s#/#.#' | xargs -P "$(getconf _NPROCESSORS_ONLN)" -I{} \
  sh -c 'out=$(python3 -m unittest {} 2>&1) || { printf "FAILED: %s\n%s\n" {} "$out"; exit 1; }'
echo "all test files passed"
