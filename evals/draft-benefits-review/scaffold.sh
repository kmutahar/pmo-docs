#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder and adds two benefits.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
sed -i.bak 's/^  currency: USD/  currency: USD\
  stage: closed/' pmo/config.yaml && rm -f pmo/config.yaml.bak
cat > pmo/registers/benefits.yaml <<'YAML'
benefits:
  - {id: BEN-001, title: Faster reports, kind: time, metric: Minutes per report, baseline: '60', target: '20', actual: '25', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}
  - {id: BEN-002, title: Fewer support calls, kind: cost, metric: Calls per month, baseline: '40', target: '10', owner: sam, review_date: 2026-09-01, status: planned, origin: stated}
YAML
script="$here/../../scripts/render_views.py"
[ -f "$script" ] || script="$here/../../skills/pmo-docs/scripts/render_views.py"
python3 "$script" >/dev/null
