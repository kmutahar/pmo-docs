---
title: "Schedule management plan - {{project}}"
type: schedule-management-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Roles and responsibilities
    columns: [Role, Name, Responsibility]
---

<!-- Reads: milestones, dependencies -->
<!-- Quotes project.rag_amber_milestone_days and project.week_start from the project config. Link to roadmap instead of repeating its tables here. -->

# Schedule management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How the schedule is planned, baselined and tracked across milestones and dependencies, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in schedule management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the milestones and dependencies registers, their rendered views and a relative Markdown link to roadmap. Never repeat the roadmap or milestones tables here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Method
<!-- The scheduling method used (from the user or house rules). Write "not recorded" when none is given. -->
{{method}}

## Units
<!-- Time units and working-week convention: quote project.week_start from the effective config and any units the user names. Write "not recorded" for anything not given. -->
- **Week start (`project.week_start`):** {{week start}}
- **Scheduling units:** {{units}}

## Milestone warning window
<!-- Quote project.rag_amber_milestone_days from the effective config and state how upcoming or slipped milestones are flagged. Write "not recorded" for any rule not given. -->
- **Warning window (`project.rag_amber_milestone_days`):** {{milestone warning days}}
- **Rule:** {{warning rule}}

## Thresholds and escalation
<!-- What schedule slippage or blocked dependency escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often schedule progress is reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
- {{review rhythm}}

## Changing this plan
<!-- Changes to this plan go through a change-request document and are logged in the changes register. State who approves changes when the user names them, else "not recorded". -->
{{change process}}

## Approval
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
