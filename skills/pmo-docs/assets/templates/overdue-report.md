---
title: "Overdue report - {{project}}"
type: overdue-report
project: "{{project}}"
manager: "{{manager}}"
period: "{{period}}"
template_version: 4
status: draft
last_updated: "{{date}}"
---

<!-- Reads: tasks, milestones, actions, risks, issues, vendors -->

# Overdue - as of {{date}}

Overdue tasks: {{overdue_tasks}}, open actions past due: {{overdue_actions}}, milestones due within {{days}} days or overdue: {{milestones_due}}, open issues: {{open_issues}}, open risks: {{open_risks}}

## Overdue tasks
<!-- overdue = due before the as-of date and not closed -->
| ID | Task | Owner | Due | Days late | Priority |
|---|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{due}} | {{days_late}} | {{priority}} |

## Open actions past due
| ID | Action | Owner | Due |
|---|---|---|---|
| {{id}} | {{text}} | {{lead}} | {{due}} |

## Milestones due within {{days}} days or overdue
<!-- {{days}} is the window used (the --days option of overdue.py, default 14) -->
| ID | Milestone | Due | Status |
|---|---|---|---|
| {{id}} | {{title}} | {{due}} | {{status}} |

## Open issues by severity
<!-- most severe first -->
| ID | Issue | Severity | Owner | Status |
|---|---|---|---|---|
| {{id}} | {{title}} | {{severity}} | {{lead}} | {{status}} |

## Open risks
| ID | Risk | Probability | Impact | Owner | Status |
|---|---|---|---|---|---|
| {{id}} | {{title}} | {{probability}} | {{impact}} | {{lead}} | {{status}} |

## Blocked tasks
<!-- open tasks whose status is one of registers.tasks.blocked, or that wait for an open task (depends_on) or open dependency (dependency); Waiting on lists those ids, empty when only the status blocks -->
| ID | Task | Owner | Due | Priority | Waiting on |
|---|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{due}} | {{priority}} | {{waiting_on}} |

## Tasks with no due date
<!-- open tasks without a due date; never infer one -->
| ID | Task | Owner | Status | Priority |
|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{status}} | {{priority}} |

## Risks and issues open past the limit
<!-- rows from overdue.py, printed only when project.overdue_after_days is set; when it is not set or nothing matches, keep the header and add one row: None -->
| ID | Title | Owner | Status | Raised | Days open |
|---|---|---|---|---|---|
| {{id}} | {{title}} | {{lead}} | {{status}} | {{raised}} | {{days_open}} |

## Vendor renewals and contract ends
<!-- rows from overdue.py (Which: renewal or end; Days is negative once past); when there are none or the project has no vendors register, keep the header and add one row: None -->
| ID | Vendor | Item | Owner | Date | Which | Days |
|---|---|---|---|---|---|---|
| {{id}} | {{vendor}} | {{item}} | {{lead}} | {{date}} | {{which}} | {{days_left}} |

## Bad due dates
<!-- the tool prints this section only when a due date cannot be read; otherwise keep the header and add one row: None -->
| Register | ID | Due |
|---|---|---|
| {{register}} | {{id}} | {{due}} |

## Suggested next steps
<!-- at most 5, each naming an id, a person and what to ask them; for a risk, the next step is its mitigation -->
- {{item}}

## Open questions
- {{question}}
