---
title: "Sprint review - {{project}}"
type: sprint-review
project: "{{project}}"
manager: "{{manager}}"
period: "{{period}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Goal progress
    columns: [ID, Goal, Status]
  - kind: required_cells
    section: Completed tasks
    columns: [ID, Task, Owner]
---

<!-- Reads: tasks, goals, issues, changes, roster -->
<!-- One sprint review records the increment demoed for the period, completed and carried-over tasks, goal progress, open issues and changes, stakeholder feedback and backlog updates. Pre-filled sections come from the registers; never invent demoed work, stakeholder feedback or backlog changes (write "- None" when none is recorded, and list gaps under Open questions). -->

# Sprint review - {{project}}

**Period:** {{period}}

## Summary
<!-- Pre-filled by generate.py from the tasks of the period: delivered + dropped + carried over = planned. -->
**Planned:** {{total}} tasks - **Delivered:** {{done}} ({{pct}}%) - **Dropped:** {{dropped}} - **Carried over:** {{carry}}

## Increment demoed
<!-- What was demonstrated to stakeholders during the review, citing completed task and goal ids in backticks. Write "- None" if nothing was demoed. -->
- {{increment}}

## Goal progress
<!-- Pre-filled by generate.py: every goal with its task completion count, acceptance date and status. Leave the script's rows unchanged; update goals.yaml first to record an acceptance. -->
| ID | Goal | Output | Tasks | Accepted on | Status |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{output}} | {{tasks}} | {{accepted_on}} | {{status}} |

## Completed tasks
<!-- Pre-filled by generate.py: tasks of the period marked done. Leave the script's rows unchanged. -->
| ID | Task | Goal | Owner | Status |
|---|---|---|---|---|
| `{{id}}` | {{title}} | {{goal}} | {{lead}} | {{status}} |

## Carried over
<!-- Pre-filled by generate.py: open tasks of the period carried over to the next period. Leave the script's rows unchanged. -->
| ID | Task | Goal | Owner | Due | Status |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{goal}} | {{lead}} | {{due}} | {{status}} |

## Open issues and changes
<!-- Pre-filled by generate.py: open issues and open change requests from the registers. Leave the script's rows unchanged. -->
| ID | Title | Owner | Status |
|---|---|---|---|
| `{{id}}` | {{title}} | {{lead}} | {{status}} |

## Stakeholder feedback
<!-- Feedback raised by stakeholders during the review, using roles or roster names only. Write "- None" when none was given. -->
- {{feedback}}

## Backlog updates
<!-- New tasks, reprioritisations or scope changes agreed after the review. Scope, priority, owner or date changes to committed work need a change request (references/govern.md). Write "- None" when none were agreed. -->
- {{update}}

## Open questions
<!-- Gaps to settle before the next period, including any note: lines from generate.py (tasks without a period or due date) and goals not yet accepted. -->
- {{question}}
