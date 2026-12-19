#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder, unchanged. Acme has no schedule entry.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
