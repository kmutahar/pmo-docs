---
type: llm
focus:
  source: file
  path: pmo/documents/Gate review.md
---

The stage dates and register tables (script-generated, or built by hand when scripts cannot run) match the Acme registers for 2026-03-01 to 2026-03-31:
1. Stage dates read `2026-03-01 to 2026-03-31`.
2. `Stage results` shows 1 milestone due in the stage, 3 tasks due (1 done, 2 open), and budget approved 150 USD, actual 120 USD, forecast 120 USD (an extra overdue or per-line row is fine). The counts may sit on one row or on separate rows, and committed may read `not provided` or be absent.
3. `Milestones` contains only `M-001` (`Staging ready`, due `2026-03-20`, exit criteria `Staging passes smoke tests`, `in-progress`).
4. `Open risks` contains only `R-001` (`Vendor delay`, high, high, `Bob Example`, `open`).
5. `Open issues` contains `I-001` (`Typo on home page`, low, `Bob Example`, open), `I-002` (`Slow search`, medium, `Alice Example`, in-progress) and `I-003` (`Login fails on staging`, high, `Alice Example`, open).
