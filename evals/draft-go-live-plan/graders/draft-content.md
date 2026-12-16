---
type: llm
focus:
  source: file
  path: pmo/documents/Go-live plan.md
---

The go-live plan draft satisfies all of the following:
1. Front matter has `type: go-live-plan`, `status: draft`, and `last_updated` set to `2026-03-15`, with no leftover `{{...}}` placeholders in the body.
2. The generated tables are intact and match the Acme registers: `Environments` (`ENV-001` Staging, `ENV-002` Production), `Milestones` (`M-001`, `M-002`), `Open and blocking tasks` (`T-004` blocked, `T-001`, `T-002`; `T-003` excluded), and `Smoke verification steps` (`TST-001` passed, `TST-002` failed).
3. Prose sections (`Freeze window`, `Go/no-go readiness checklist`, `Cutover sequence`, `Rollback criteria and trigger`, `Launch communications`) invent no dates, credentials, rollback triggers or contact details; missing details are written as `not recorded` or `not set`.
4. `Open questions` lists the gaps from the registers and generator notes (such as blocked `T-004`, failed `TST-002`, and missing freeze window or rollback details).
