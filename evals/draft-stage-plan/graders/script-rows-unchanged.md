---
type: llm
focus:
  source: file
  path: pmo/documents/Stage plan.md
---

The script-generated stage dates and register tables are left intact and match the Acme registers for 2026-03-01 to 2026-03-31:
1. Stage dates read `2026-03-01 to 2026-03-31`.
2. `Deliverables` contains only `GL-001` (`Launch portal beta`, `Beta site`, `Ten users sign in`, `Alice Example`, `2026-04-30`).
3. `Milestones` contains only `M-001` (`Staging ready`, start `not set`, due `2026-03-20`, `Alice Example`, `Staging passes smoke tests`, `in-progress`).
4. `Tasks` contains only open March tasks `T-001` (`Set up staging server`, `GL-001`, `Alice Example`, due `2026-03-10`, `high`, `in-progress`) and `T-002` (`Design login page`, `GL-001`, `Bob Example`, start `2026-03-18`, due `2026-03-25`, `medium`, `not-started`), and omits closed `T-003` and April task `T-004`.
5. `Team and capacity` lists `Alice Example` (`2026-03`, 20 working, 2 leave, 18 available, 1 open task) and `Bob Example` (`2026-03`, 20 working, 0 leave, 20 available, 1 open task).
6. `Budget` lists only `B-001` (`Hosting`, `opex`, `2026-03`, approved `150`, actual `120`, committed `not provided`, forecast `120`) and omits undated `B-002` and `B-003`.
7. `Tests` lists only `TST-002` (`Login with valid credentials`, `T-002`, `acceptance`, `failed`, `Bob Example`) and omits `TST-001`.
