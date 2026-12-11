---
title: "Change management plan - {{project}}"
type: change-management-plan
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

<!-- Reads: changes -->
<!-- Quotes vocab.change_status from the project config. Link to change-request documents instead of repeating the changes table here. -->

# Change management plan - {{project}}

## Purpose and scope
<!-- What this plan governs (scope, schedule, cost, owner or baseline changes) and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How change requests are raised, assessed, decided and implemented, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in change control. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the changes register, its rendered view and relative Markdown links to change-request documents. Never repeat the changes table here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Who decides
<!-- Who holds approval authority for changes (and any tiers by impact), from the user or house rules. Never invent a name or limit; write "not recorded" when none is given. -->
{{decision authority}}

## Change steps
<!-- Quote vocab.change_status from the effective config and describe the steps a change follows from request to implementation, from the user and house rules. Write "not recorded" for any step not given. -->
- **Change statuses (`vocab.change_status`):** {{change statuses}}
- **Steps:** {{change steps}}

## Thresholds and escalation
<!-- What impact or disagreement escalates a change request and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often open and decided changes are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
