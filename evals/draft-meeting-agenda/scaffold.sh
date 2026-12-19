#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder. Expected on 2026-03-16: DEC-002 and CR-001
# need a decision, ACT-001 is open, T-001 is overdue, R-001 is a high risk.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
