---
type: llm
weight: 2
---

As of 2026-03-15 the Acme registers give (the judge cannot read them): overdue tasks: only `T-001` Set up staging server (due 2026-03-10, in progress). Blocked tasks: `T-004` Pick a payment vendor (status blocked, "Waiting for budget", depends on dependency `D-002`); `T-002` Design login page may also be named as blocked or at risk, as it waits on `T-001` (`depends_on`) and dependency `D-001` although its status is not-started (due 2026-03-25). `T-003` Write API outline is done (due 2026-03-05), so neither `T-002` nor `T-003` is overdue. A good final answer names `T-001` as the overdue task and `T-004` as blocked (mentioning real dependency ids `D-001`/`D-002` is fine). Fail the answer if it leaves out `T-001` or `T-004`, calls `T-003` overdue or blocked, calls `T-002` overdue, or invents a task id that is not `T-001` to `T-004`.
