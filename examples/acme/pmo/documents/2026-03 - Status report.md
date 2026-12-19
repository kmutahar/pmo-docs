---
title: "Status report - Acme Portal"
type: status-report
project: "Acme Portal"
manager: "Sam Example"
period: "2026-03"
template_version: 3
status: draft
generated_with: "--as-of 2026-03-15"
source_hashes: {tasks: "7c65bade", milestones: "c0d7b340", risks: "68de66ca", issues: "4c480fa4", changes: "9be2a105", actions: "f49d51d8", decisions: "4d1628a0", teams: "597f535a"}
last_updated: "2026-03-15"
---

<!-- Reads: tasks, milestones, risks, issues, changes, actions, decisions, teams -->

# Status report - Acme Portal

**Period:** 2026-03

**Overall:** red - top-priority task T-001 is overdue
**Progress:** 1/4 tasks done (25%), first report

## Summary
API outline (`T-003`) is done. Staging setup (`T-001`) is overdue and payment vendor selection (`T-004`) is blocked on vendor contract terms (`D-002`). Next up: finish staging and unblock the vendor choice.

## Progress by priority

<!-- one row per priority level used by the tasks (a level of vocab.priority_order, not a goal) -->

| Priority | Done / Total | In progress | Blocked | RAG | Comment |
|---|---|---|---|---|---|
| high | 0 / 1 | 1 | 0 | red | T-001 overdue |
| medium | 0 / 2 | 0 | 1 | amber | T-004 blocked on D-002 |
| low | 1 / 1 | 0 | 0 | green | T-003 done |

## Progress by team

<!-- one row per team in the teams register -->

| Team | Done / Total | In progress | Blocked | Main changes |
|---|---|---|---|---|
| Platform | 1 / 2 | 1 | 0 | T-003 done; T-001 overdue |
| Web | 0 / 2 | 0 | 1 | T-004 blocked; T-007 dropped |

## Completed since last report
- Write API outline `T-003`

## Planned next

- Set up staging server `T-001` - Alice Example - 2026-03-10
- Design login page `T-002` - Bob Example - 2026-03-25
- Pick a payment vendor `T-004` - Bob Example - 2026-04-01

## Blockers and decisions needed

<!-- every blocked task that is not closed, whatever its period, then the open items that need a decision (proposed decisions and change requests): who is needed and by when -->

| ID | Item | Needed from | By when |
|---|---|---|---|
| T-004 | Pick a payment vendor | Bob Example | 2026-04-01 |
| DEC-002 | Host on shared cloud | Sam Example | not set |
| CR-001 | Add dark mode | not set | not set |

## Decisions and changes

<!-- entries dated in the period -->

| ID | Title | Status | Date |
|---|---|---|---|
| CR-003 | Add SMS sign-in | rejected | 2026-03-02 |
| CR-001 | Add dark mode | proposed | 2026-03-06 |
| DEC-002 | Host on shared cloud | proposed | 2026-03-09 |

## Risks and issues: changes since last report

<!-- risks and issues added, closed or changed in status since the last snapshot (`where.py --delta`); with no snapshot, every open one -->

- No snapshot yet: every open risk and issue is listed.
- Vendor delay `R-001` - open
- Slow search on large data `R-003` - mitigating
- Typo on home page `I-001` - open
- Slow search `I-002` - in-progress
- Login fails on staging `I-003` - open

## Trend

<!-- task, risk, issue and action status counts in the snapshots of the period (a weekly report looks back four weeks); fewer than two snapshots give one `None` row -->

| Snapshot | Tasks | Risks | Issues | Actions |
|---|---|---|---|---|
| None |  |  |  |  |

## Milestones

| ID | Milestone | Due | Status |
|---|---|---|---|
| M-001 | Staging ready | 2026-03-20 | in-progress |

## Notes on data

<!-- the RAG rule used, anything inferred, unverified or missing -->

- RAG rule: weekly-status; overdue measured at 2026-03-15; registers read on 2026-03-15.
- Tasks counted: period 2026-03; completed before 2026-03: 1.
- No git evidence used.

## Open questions
- None
