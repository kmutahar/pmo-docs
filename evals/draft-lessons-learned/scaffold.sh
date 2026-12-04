#!/usr/bin/env bash
# Copies the fake Acme project (examples/acme) into the working folder and sets pmo/.me.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../examples/acme/." .
echo "sam" > pmo/.me
