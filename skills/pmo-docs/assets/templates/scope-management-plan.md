---
title: "Scope management plan - {{project}}"
type: scope-management-plan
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

<!-- Reads: goals, requirements -->
<!-- Link to the scope-wbs document instead of repeating the WBS tree or WBS dictionary here. -->

# Scope management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How project scope is planned, baselined and controlled, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in scope definition and acceptance. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the goals and requirements registers, their rendered views and a relative Markdown link to the scope-wbs document. Never repeat the scope-wbs tables or tree here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## How scope is defined and the WBS built
<!-- How goals, requirements and WBS numbers are structured and baselined, from the user, house rules and Planning rules. Write "not recorded" when none is given. -->
{{scope definition and wbs}}

## How deliverables are accepted
<!-- How each goal's acceptance criterion is checked and signed off (accepted_by and accepted_on on goals), from the user and house rules. Write "not recorded" when none is given. -->
{{deliverable acceptance}}

## Thresholds and escalation
<!-- What scope variance or boundary question escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often scope is reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
