---
title: "Decision log - Acme Portal"
type: decision-log
project: "Acme Portal"
manager: "Sam Example"
template_version: 1
status: finished
generated_with: "--as-of 2026-03-15"
source_hashes: {decisions: "4d1628a0"}
last_updated: "2026-03-15"
---


# Decision log - Acme Portal

## Summary


| ID | Decision | Status | Date | Decided by |
|---|---|---|---|---|
| `DEC-001` | Release every Thursday | accepted | 2026-02-12 | Sam Example |
| `DEC-002` | Use the shared cloud account | proposed | 2026-03-09 | Sam Example |
| `DEC-003` | Use in-memory session store | superseded | 2026-02-05 | Alice Example |
| `DEC-004` | Persist sessions in the main database | accepted | 2026-02-18 | Sam Example |

## Decisions


### DEC-001 - Use weekly releases
- **Status:** accepted - **Date:** 2026-02-12 - **Decided by:** Sam Example
- **Context:** Team wants steady delivery
- **Decision:** Release every Thursday
- **Options considered:** weekly, monthly
- **Consequences:** Smaller changes
- **Supersedes / related:** none

### DEC-002 - Host on shared cloud
- **Status:** proposed - **Date:** 2026-03-09 - **Decided by:** Sam Example
- **Context:** Need cheap hosting
- **Decision:** Use the shared cloud account
- **Options considered:** shared, own
- **Consequences:** Lower cost
- **Supersedes / related:** `DEC-001`

### DEC-003 - Store sessions in memory
- **Status:** superseded - **Date:** 2026-02-05 - **Decided by:** Alice Example
- **Context:** Quick start for local dev
- **Decision:** Use in-memory session store
- **Options considered:** memory, database
- **Consequences:** Lost on restart
- **Supersedes / related:** none

### DEC-004 - Store sessions in database
- **Status:** accepted - **Date:** 2026-02-18 - **Decided by:** Sam Example
- **Context:** Staging restarts dropped logins
- **Decision:** Persist sessions in the main database
- **Options considered:** database, redis
- **Consequences:** Survives restarts without another service
- **Supersedes / related:** `DEC-003`

## Open questions
- None
