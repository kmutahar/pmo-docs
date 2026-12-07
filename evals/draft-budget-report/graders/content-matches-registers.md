---
type: llm
weight: 2
focus: {source: file, path: pmo/documents/2026-03 - Budget report.md}
---

The March 2026 budget report (`pmo/documents/2026-03 - Budget report.md`) is a draft for "Acme Portal" that matches the Acme budget register, with every amount in USD (the project currency):

- Front matter has `type: budget-report`, `status: draft` and `period: 2026-03` (quoted or plain).
- Budget lines has `B-001` "Hosting" (opex, baseline 150, approved 150, actual 120, forecast 120, variance -30), `B-002` "Payment vendor fee" (baseline 50; approved, actual, forecast and variance empty or `not set`, never 0) and `B-003` "Design licence" (30 EUR converted at 1.08: baseline 32.4, actual 32.4, forecast 32.4; no approved, so no variance).
- The Summary names a RAG and the totals: forecast total 152.4 USD against approved total 150 USD, so amber (up to 10% over). Green or red is wrong; `not set` is wrong.
- Variance by category lists `opex` and the rows with no category as `not set`; Variance by period lists `2026-03` and the rows with no period as `not set`. A sum of no values is empty, not 0.
- Over budget reads `None` (no row has a forecast above its approved amount).
- Changes affecting the budget lists no invented change request; `None`, or a `changes` register entry whose impact touches cost, by id.
- No amount is invented; missing fields read `not set`, `not provided` or `not recorded`, or are left empty in a table cell.
