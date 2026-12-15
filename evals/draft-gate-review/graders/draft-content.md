---
type: llm
focus:
  source: file
  path: pmo/documents/Gate review.md
---

The agent-drafted parts of the gate review satisfy all of the following:
1. Front matter has `type: gate-review`, `status: draft`, `last_updated` set to `2026-03-15`; title and heading use "March staging" without leftover `{{...}}` placeholders.
2. `Achievements and gaps` is concise and uses only Acme facts (for example `M-001` is still open and `T-001` is in progress); it invents no unrecorded detail.
3. `Options` and `Recommendation` propose Go, Conditional Go or Hold with reasons from the tables and invent no figures, dates or thresholds.
4. `Decision` is left blank: no decision, name, date or signature is filled in.
5. `Open questions` lists genuine gaps (for example the end milestone is not set) or says `None` only if nothing is missing.
