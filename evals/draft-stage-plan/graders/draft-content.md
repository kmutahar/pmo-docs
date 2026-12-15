---
type: llm
focus:
  source: file
  path: pmo/documents/Stage plan.md
---

The agent-drafted parts of the stage plan satisfy all of the following:
1. Front matter has `type: stage-plan`, `status: draft`, `last_updated` set to `2026-03-15`, and `editor: sam`; title and heading use "March staging" without leftover `{{...}}` placeholders outside HTML comments.
2. `Stage goal` and `Quality checks` are filled concisely from Acme facts without inventing unrecorded details.
3. `Tolerances` marks unstated time, cost, scope, and quality tolerances as `not recorded` or `not set` (invents no numeric thresholds, day buffers, or percentages).
4. `Risks` cites open risk `R-001` (`Vendor delay`) and does not list closed risk `R-002` as an active stage risk.
5. `Open questions` lists the missing stage tolerances and any other genuine gaps.
