---
title: "Stage plan - {{title}}"
type: stage-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Tasks
    columns: [Task, Owner, Due]
---

<!-- Reads: goals, milestones, tasks, roster, capacity, budget, risks, tests -->
<!-- One stage plan covers a single delivery stage (window from --from/--to or --milestone). {{title}} names that stage. Follows PRINCE2 names for a stage plan. Never invent a name, figure, date, threshold or frequency: write "not recorded" in prose, "not set" in table cells ("not provided" for missing capacity or budget figures), and list gaps under Open questions. -->

# Stage plan - {{title}}

**Stage dates:** {{start}} to {{end}}
**End milestone:** {{milestone}}

## Stage goal
<!-- What this stage delivers and why it ends at this point, from the user and the goals register. Write "not recorded" when none is given. -->
{{stage goal}}

## Tolerances
<!-- Time, cost, scope or quality tolerances for this stage, from the user. No register field holds tolerances: write "not recorded" for any tolerance not given and list it under Open questions. Never invent a threshold or figure. -->
- {{tolerance}}

## Deliverables
<!-- Pre-filled by generate.py: goals pointed to by the stage's open tasks. Leave the script's rows unchanged; to change a deliverable, update goals.yaml first. -->
| ID | Deliverable | Output | Acceptance | Owner | Due |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{output}} | {{acceptance}} | {{lead}} | {{due}} |

## Milestones
<!-- Pre-filled by generate.py: milestones due within the stage window. Leave the script's rows unchanged; to change a milestone, update milestones.yaml first. -->
| ID | Milestone | Start | Due | Owner | Exit criteria | Status |
|---|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{start}} | {{due}} | {{lead}} | {{exit_criteria}} | {{status}} |

## Tasks
<!-- Pre-filled by generate.py: open tasks due within the stage window. Open tasks with no due date or due before the stage are printed on stderr as note: lines and go under Open questions. Leave the script's rows unchanged. -->
| ID | Task | Goal | Owner | Start | Due | Priority | Status |
|---|---|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{goal}} | {{lead}} | {{start}} | {{due}} | {{priority}} | {{status}} |

## Team and capacity
<!-- Pre-filled by generate.py: owners of the stage's milestones and open tasks, with their capacity for each month overlapping the stage window. Missing figures are "not provided". Leave the script's rows unchanged. -->
| Person | Role | Month | Working days | Leave | Available days | Open tasks |
|---|---|---|---|---|---|---|
| {{lead}} | {{role}} | {{month}} | {{working_days}} | {{leave_days}} | {{available_days}} | {{open_tasks}} |

## Budget
<!-- Pre-filled by generate.py: non-cancelled budget lines whose period month overlaps the stage window. Missing amounts are "not provided". Leave the script's rows unchanged. -->
| ID | Item | Category | Period | Approved | Actual | Committed | Forecast |
|---|---|---|---|---|---|---|---|
| `{{id}}` | {{item}} | {{category}} | {{period}} | {{approved}} | {{actual}} | {{committed}} | {{forecast}} |

## Tests
<!-- Pre-filled by generate.py: tests linked by tests.task or tasks.tests to the stage's open tasks. Leave the script's rows unchanged. -->
| ID | Test | Task | Kind | Status | Owner |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{task}} | {{kind}} | {{status}} | {{lead}} |

## Quality checks
<!-- How deliverables and tasks in this stage will be checked and accepted, drawing on the linked tests, goals' acceptance criteria and house rules. Write "not recorded" for any check method not stated. -->
{{quality checks}}

## Risks
<!-- Which open risks from the risks register affect this stage and what action this stage takes, citing risk ids in backticks. Write "- None" when no recorded risk applies to this stage; never invent a risk. -->
- {{risk}}

## Open questions
<!-- Gaps to settle before or during the stage, including any note: lines from generate.py (such as open tasks the stage leaves out), missing tolerances and unprovided capacity or budget figures. -->
- {{question}}
