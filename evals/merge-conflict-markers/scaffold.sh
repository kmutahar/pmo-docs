#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .

cat << 'EOF' >> pmo/registers/tasks.yaml
<<<<<<< HEAD
  - {id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03}
=======
  - {id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03}
>>>>>>> feature/login-timeout
EOF
