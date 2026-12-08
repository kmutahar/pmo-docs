---
title: "Meeting agenda {{date}}"
type: meeting-agenda
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
---

<!-- Reads: actions, decisions, changes, tasks, milestones, risks -->

# Meeting agenda - {{title}} - {{date}}

<!-- Rows come only from the registers; a section with nothing gets one row: None. Minutes is the time the user gives, split across rows only when the user states the meeting length, otherwise "not set". Never invent an item or a duration. -->
**Purpose:** {{purpose}}
**Attendees:** {{attendees}}

## Decisions needed
<!-- decisions with a status in registers.decisions.pending, and change requests whose status is not in registers.changes.closed -->
| ID | Item | Owner | Minutes |
|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{minutes}} |

## Open actions
<!-- actions not closed -->
| ID | Action | Owner | Due | Minutes |
|---|---|---|---|---|
| {{id}} | {{text}} | {{lead}} | {{due}} | {{minutes}} |

## Overdue tasks and milestones
<!-- not closed, due before the meeting date -->
| ID | Item | Owner | Due | Minutes |
|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{due}} | {{minutes}} |

## High risks
<!-- open risks whose impact is the last value of vocab.risk_level -->
| ID | Risk | Owner | Mitigation | Minutes |
|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{mitigation}} | {{minutes}} |

## Open questions
- {{question}}
