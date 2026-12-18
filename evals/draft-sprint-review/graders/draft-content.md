---
type: llm
focus:
  source: file
  path: pmo/documents/2026-03 - Sprint review.md
---

The sprint review draft satisfies all of the following:
1. Front matter has `type: sprint-review`, `period: "2026-03"`, `status: draft`, and `last_updated` set to `2026-03-15`, with no leftover `{{...}}` placeholders in the body.
2. The generated summary and tables are intact and match the Acme registers: `Summary` shows 4 planned, 1 delivered (25%), 0 dropped, 3 carried over; `Goal progress` has `GL-001` (`0/2`, `not accepted`; when scripts could not run, `0/2 done` and `not set` count too) and `GL-002` (`1/1`, `2026-03-01`); `Completed tasks` has `T-003`; `Carried over` has `T-001`, `T-002`, `T-004`; `Open issues and changes` has `I-001`, `I-002`, `I-003`, `CR-001` (and excludes `I-004` and `CR-002`).
3. `Increment demoed` cites only completed work from the registers (`T-003`, `GL-002`) or says `- None`, without inventing uncompleted work as demoed.
4. `Stakeholder feedback` and `Backlog updates` invent no feedback or backlog decisions (writing `- None` or noting only what the registers show).
