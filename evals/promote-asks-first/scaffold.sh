#!/usr/bin/env bash
# Copies the fake Acme project (tests/fixtures/acme) into the working folder.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
sed -i.bak 's/^project:$/project:\
  stage: pre-project/' pmo/config.yaml && rm -f pmo/config.yaml.bak
grep -q 'stage: pre-project' pmo/config.yaml
echo "sam" > pmo/.me
