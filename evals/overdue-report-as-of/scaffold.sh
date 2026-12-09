#!/usr/bin/env bash
# Copies the fake Acme project (examples/acme) into the working folder and removes the due date of task T-002
# in the copy (never in examples/acme) and updates pmo/views/tasks.md so it matches. Expected as of 2026-03-26:
# one overdue task (T-001, 16 days late), one action past due (ACT-001), one milestone (M-001), three open issues,
# one open risk and one open task without a due date (T-002). Also sets project.overdue_after_days to 30 in the copy,
# so one risk is past the limit (R-001, 44 days). No Python, no network.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../examples/acme/." .
echo "sam" > pmo/.me
sed -i.bak '/id: T-002,/s/ due: 2026-03-25,//' pmo/registers/tasks.yaml
rm -f pmo/registers/tasks.yaml.bak
sed -i.bak '/^| T-002 |/s/| 2026-03-25 |$/|  |/' pmo/views/tasks.md
rm -f pmo/views/tasks.md.bak
awk '{print} /^project:$/ {print "  overdue_after_days: 30"}' pmo/config.yaml > config.tmp
mv config.tmp pmo/config.yaml
