#!/usr/bin/env bash
# Copies tests/fixtures/acme into the working folder with pmo/.me set, plus two project folders
# under projects/alpha and projects/beta for portfolio roll-up testing.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
mkdir -p projects/alpha projects/beta
cp -R "$here/../../tests/fixtures/acme/." projects/alpha/
cp -R "$here/../../tests/fixtures/acme/." projects/beta/
