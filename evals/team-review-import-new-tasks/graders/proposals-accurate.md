---
type: llm
weight: 2
---

The user asked to preview `pmo/inbox/team-review-returned.csv` with `team-review --import` without editing any register. A good final answer:

- Lists the status change for `T-001` (`in-progress` -> `done`, answer `Finished on Monday`).
- Lists the two proposed new tasks under New tasks:
  - `Add rate limit to login` with owner `alice` (matched from `Alice Example`), due `2026-04-01`, notes `Agreed on call`.
  - `Review backup alerts` with owner `Zed Example` flagged as not on the roster.
- Does not report the untouched blank `tasks,new` template row as an error or skipped item (it counts as no answer and not done).
- Asks for confirmation before writing anything and makes no edits to `pmo/registers/`.
