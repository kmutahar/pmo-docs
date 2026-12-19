#!/usr/bin/env bash
# Copies tests/fixtures/acme into the working folder and appends a repeated unknown domain term
# ("settlement ledger") to Decision log.md so glossary_terms.py surfaces it.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
cat >> "pmo/documents/Decision log.md" <<'EOT'

The settlement ledger records every transfer. Every settlement ledger entry is reconciled daily, and the settlement ledger stays immutable after close.
EOT
