---
title: "Resource management plan - {{project}}"
type: resource-management-plan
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

<!-- Reads: roster, teams, capacity, raci -->
<!-- Link to capacity-plan and raci-matrix instead of repeating their tables here. -->

# Resource management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How people, work streams (teams), capacity and responsibilities are planned and managed, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in resource management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the roster, teams, capacity and raci registers, their rendered views and relative Markdown links to capacity-plan and raci-matrix. Never repeat their tables here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Adding and releasing people
<!-- How people are added to the roster, assigned to teams and released when their work ends, from the user and house rules. Write "not recorded" when none is given. -->
{{adding and releasing people}}

## Leave
<!-- How planned and unplanned leave is recorded in the capacity register (leave_days and working_days) and covered, from the user and house rules. Never invent a notice period; write "not recorded" when none is given. -->
{{leave rules}}

## Thresholds and escalation
<!-- What overload, staffing gap or single-person concentration escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often capacity and staffing are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
