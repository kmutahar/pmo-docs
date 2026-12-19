#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .

echo "alice" > pmo/.me
sed -i.bak 's/^type: status-report/type: status-report\
editor: bob/' "pmo/documents/2026-03 - Status report.md"
rm -f "pmo/documents/2026-03 - Status report.md.bak"
