#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .

cat << 'EOF' >> pmo/registers/tasks.yaml
  - {id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03}
  - {id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03}
EOF

cat << 'EOF' >> pmo/registers/changes.yaml
  - {id: CR-003, title: Fix login timeout on mobile, requested_by: bob, date: 2026-03-08, description: Timeout fix, impact: Fast fix, status: proposed, decided_by: null, decided_on: null, related_tasks: [T-005]}
EOF

cat << 'EOF' >> pmo/registers/dependencies.yaml
  - {id: D-003, type: internal, from: T-005, to: T-003, text: Release notes need API outline, status: open}
EOF
