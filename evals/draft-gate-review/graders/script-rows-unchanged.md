---
type: llm
focus:
  source: file
  path: pmo/documents/Gate review.md
---

The script-generated stage dates and register tables are left intact and match the Acme registers for 2026-03-01 to 2026-03-31:
1. Stage dates read `2026-03-01 to 2026-03-31`.
2. `Stage results` reads: milestones due in the stage `1 (0 closed, 1 open)`; tasks due in the stage `3 (1 closed, 2 open)`; budget approved `150 USD`, actual `120 USD`, committed `not provided`, forecast `120 USD`.
3. `Milestones` contains only `M-001` (`Staging ready`, due `2026-03-20`, exit criteria `Staging passes smoke tests`, `in-progress`).
4. `Open risks` contains only `R-001` (`Vendor delay`, high, high, `Bob Example`, `open`).
5. `Open issues` contains `I-001` (`Typo on home page`, low, `Bob Example`, open), `I-002` (`Slow search`, medium, `Alice Example`, in-progress) and `I-003` (`Login fails on staging`, high, `Alice Example`, open).
