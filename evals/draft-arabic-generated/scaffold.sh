#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder with languages.draft: ar.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
rm -f "pmo/documents/2026-03 - Status report.md"
python3 - <<'EOF'
import re
from pathlib import Path
p = Path("pmo/config.yaml")
text = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", p.read_text(encoding="utf-8"))
p.write_text(text + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
EOF
# In a clone the skill is at skills/pmo-docs; under dev/run-evals it is the plugin root.
skill="$here/../../skills/pmo-docs"; [ -d "$skill" ] || skill="$here/../.."
python3 "$skill/scripts/render_views.py" --project . >/dev/null
