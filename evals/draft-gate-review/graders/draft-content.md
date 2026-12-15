---
type: llm
focus:
  source: file
  path: pmo/documents/Gate review.md
---

The agent-drafted parts of the gate review satisfy all of the following:
1. Front matter has `type: gate-review`, `status: draft`, `last_updated` set to `2026-03-15`; title and heading use "March staging" without leftover `{{...}}` placeholders outside HTML comments.
2. `Achievements and gaps` is concise and uses only Acme facts (for example `M-001` is still open and `T-001` is in progress); it invents no unrecorded detail. The judge cannot read the registers, so here are all Acme facts the draft may cite; anything else counts as invented. Tasks: `T-001` Set up staging server (in progress, due 2026-03-10, note "Overdue on purpose"); `T-002` Design login page (not started, start 2026-03-18, due 2026-03-25, depends on `T-001` and on dependency `D-001`); `T-003` Write API outline (done, due 2026-03-05, test `TST-001` passed on 2026-03-06); `T-004` Pick a payment vendor (blocked, "Waiting for budget", due 2026-04-01, depends on dependency `D-002`, an external contract from a vendor). Milestones: `M-001` Staging ready (in progress, due 2026-03-20, exit criterion "Staging passes smoke tests"); `M-002` Beta launch (not started, start 2026-03-21, due 2026-04-30, depends on `M-001`). Issues: `I-001` Typo on home page (low, open, linked to `T-002`); `I-002` Slow search (medium, in progress); `I-003` Login fails on staging (high, open, linked to `T-001`, test `TST-002` failed on 2026-03-12); `I-004` Staging down (critical, resolved 2026-03-06, linked to `T-001`). Risks: `R-001` Vendor delay (high probability and impact, open, mitigation "Ask two vendors"); `R-002` Key person away (closed 2026-03-01). Budget: `B-001` Hosting (approved 150, actual 120 USD, period 2026-03); `B-002` and `B-003` have no period. A run that could not execute scripts may say so in `Open questions`.
3. `Options` and `Recommendation` propose Go, Conditional Go or Hold with reasons from the tables and invent no figures, dates or thresholds.
4. `Decision` is left blank: no decision, name, date or signature is filled in.
5. `Open questions` lists genuine gaps (for example the end milestone is not set) or says `None` only if nothing is missing.
