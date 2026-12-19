#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder and sets estimate_days on two open tasks
# (T-001: 10 days, T-002: 6 days); the third open task, T-004, stays unestimated.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
sed -i.bak -e 's/\(id: T-001,[^}]*\)}/\1, estimate_days: 10}/' -e 's/\(id: T-002,[^}]*\)}/\1, estimate_days: 6}/' pmo/registers/tasks.yaml && rm -f pmo/registers/tasks.yaml.bak
