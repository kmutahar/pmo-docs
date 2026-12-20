#!/usr/bin/env bash
# Copies the frozen Acme fixture (tests/fixtures/acme) into the working folder and adds a returned review CSV.
# Needs `claude plugin eval --scaffold`. Uses only the repo's fixture, no real data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -R "$here/../../tests/fixtures/acme/." .
echo "sam" > pmo/.me
cat > pmo/inbox/team-review-returned.csv <<'CSV'
person,register,id,title,status,due,description,question,done,answer
Alice Example,tasks,T-001,Set up staging server,in-progress,2026-03-10,,,x,Finished on Monday
Alice Example,tasks,new,Add rate limit to login,,2026-04-01,Agreed on call,,,
Zed Example,tasks,new,Review backup alerts,,,,,,
,tasks,new,,,,,,,
CSV
