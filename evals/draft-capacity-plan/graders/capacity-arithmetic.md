---
type: llm
weight: 3
focus:
  source: file
  path: pmo/documents/2026-03 - Capacity plan.md
---

The `Capacity by person` table matches the Acme registers for 2026-03. The judge cannot read the registers, so here are the expected values (a hand-built table is fine; extra columns are fine; a run that could not execute scripts may say so in `Open questions`). Capacity: Alice Example has 20 working days and 2 leave days, so 18 available days; Bob Example has 20 working days and 0 leave days, so 20 available days. Open tasks: Alice has 1 (`T-001`, estimate 10 days), Bob has 2 (`T-002`, estimate 6 days, and `T-004`, no estimate); nobody is unassigned. Estimated days: Alice 10, Bob 6. Load = estimated days / available days: Alice 56% (10/18), Bob 30% (6/20). Bob's load covers only the estimated task: the draft says one open task (`T-004`) has no `estimate_days`, in the table or in `Open questions`. The draft invents no other figure. `Overloaded or at risk` states the flag rule it uses and, with these loads, flags nobody as overloaded (or says no one is over capacity); `Recommendations` name task ids and people from this list and do not invent dates. Front matter has `type: capacity-plan`, `status: draft` and `template_version: 2`.
