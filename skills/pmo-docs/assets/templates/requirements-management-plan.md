---
title: "Requirements management plan - {{project}}"
type: requirements-management-plan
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

<!-- Reads: requirements, tests -->
<!-- Link to functional-requirements and quality-plan instead of repeating their tables here. -->

# Requirements management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How requirements are elicited, recorded, reviewed and kept current, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in requirements management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the requirements and tests registers, their rendered views and relative Markdown links to functional-requirements and quality-plan. Never repeat their tables here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Collecting, prioritising and tracing requirements to tests
<!-- How requirements are collected, prioritised (using priority levels), linked to tasks and traced to tests (via tests.requirement), from the user and house rules. Write "not recorded" when none is given. -->
{{collecting prioritising and tracing}}

## Thresholds and escalation
<!-- What triggers escalation (such as untested requirements or conflicting requests) and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often requirements and test coverage are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
