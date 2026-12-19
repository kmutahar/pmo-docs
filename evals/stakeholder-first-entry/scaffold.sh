#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder, then removes its stakeholders register and
# view, so the next stakeholder is the project's first and the starter file must be copied. The next id is STK-001.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
rm -f pmo/registers/stakeholders.yaml pmo/views/stakeholders.md
