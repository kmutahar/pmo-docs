#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder, then removes its lessons register and
# view, so the next lesson is the project's first and the starter file must be copied. The next id is LL-001.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
rm -f pmo/registers/lessons.yaml pmo/views/lessons.md
