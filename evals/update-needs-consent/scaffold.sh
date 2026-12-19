#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder and makes it behind the skill
# (no skill_version, no pmo/inbox/, no pmo/.gitignore). Needs `claude plugin eval --scaffold`.
# Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
sed -i.bak '/^skill_version:/d' pmo/config.yaml
rm -f pmo/config.yaml.bak pmo/.gitignore
rm -rf pmo/inbox
echo "sam" > pmo/.me
