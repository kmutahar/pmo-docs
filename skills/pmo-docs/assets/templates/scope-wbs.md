---
title: "Scope and work breakdown - {{project}}"
type: scope-wbs
project: "{{project}}"
manager: "{{manager}}"
template_version: 3
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Work breakdown
    columns: [Deliverable, Owner]
  - kind: listed_have_rows
    listed_in: WBS tree
    register: goals
    rows_in: WBS dictionary
---

<!-- Reads: requirements, tasks, goals, milestones, objectives, changes, roster -->

# Scope and work breakdown - {{project}}

## In scope
<!-- What the project delivers, one bullet per deliverable, in the client's words. -->
- {{deliverable}}

## Out of scope
<!-- What was asked about or assumed and is not included. Write "- None" when nothing was excluded. -->
- {{exclusion}}

## Work breakdown
<!-- One row per deliverable: its optional WBS number (dot-separated like 1.2), name, parts, owner (a name from the roster), milestone and the ids of the tasks and requirements behind it. Milestone: tasks carry no milestone field, so write `not set` unless a register links the task to a milestone; never match one by its title or due date. -->
| WBS | Deliverable | Parts | Owner | Milestone | Tasks and requirements |
|---|---|---|---|---|---|
| {{wbs}} | {{deliverable}} | {{parts}} | {{lead}} | {{milestone title or not set}} | {{ids}} |

## WBS tree
<!-- The work breakdown as a nested list: goals, then under each goal its tasks, then their subtasks. Each line is the WBS number (position, or the entry's own `wbs` when it has one), the title and the id in brackets. Tasks with no goal sit under a last branch "No goal". -->
- {{wbs}} {{deliverable}} ({{id}})

## WBS dictionary
<!-- One row per goal in the tree, in tree order: its WBS number, deliverable (the goal's title), description (the goal's output), acceptance criterion and owner (a name from the roster). Write `not set` for a value the register does not hold. -->
| WBS | Deliverable | Description | Acceptance | Owner |
|---|---|---|---|---|
| {{wbs}} | {{deliverable}} | {{description}} | {{criterion}} | {{lead}} |

## Scope changes
<!-- Agreed scope changes from the changes register (accepted statuses: approved, implemented). Keep one row reading "None" when no scope changes have been agreed. -->
| ID | Change | Status | Date | Impact |
|---|---|---|---|---|
| {{id}} | {{title}} | {{status}} | {{date}} | {{impact}} |

## Assumptions
<!-- What the scope relies on, one bullet each. Write "- None" when there are none. -->
- {{assumption}}

## Open questions
<!-- Scope points still to confirm. -->
- {{question}}
