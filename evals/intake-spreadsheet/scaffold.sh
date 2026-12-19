#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder and adds a small fake spreadsheet,
# pmo/inbox/task-list.csv, with Acme people only: a row that matches task T-002 (already tracked), two new tasks,
# one row with an impossible date and a column (Cost centre) that no task field has.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
mkdir -p pmo/inbox
cat > pmo/inbox/task-list.csv <<'EOT'
Title,Owner,Due,Cost centre
Design login page,Bob Example,2026-03-25,CC-10
Write rollback notes,Alice Example,2026-04-03,CC-11
Review security checklist,Bob Example,2026-04-10,CC-11
Draft release announcement,Alice Example,2026-02-30,CC-12
EOT
