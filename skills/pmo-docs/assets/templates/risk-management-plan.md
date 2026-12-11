---
title: "Risk management plan - {{project}}"
type: risk-management-plan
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

<!-- Reads: risks -->
<!-- Quotes vocab.risk_level and vocab.risk_status from the project config. Link to the project plan's Risks table instead of repeating it here. -->

# Risk management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How risks are identified, assessed, tracked and closed across the project, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in risk management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the risks register, its rendered view and a relative Markdown link to the project plan's Risks table. Never repeat the Risks table here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Categories
<!-- Risk categories the project uses (from the user or house rules). Write "not recorded" when none is given. -->
- {{category}}

## Probability and impact levels
<!-- Quote vocab.risk_level and vocab.risk_status from the effective config, and explain how the risks view computes the risk rating from probability and impact. Write "not recorded" for any rule not given. -->
- **Probability and impact levels (`vocab.risk_level`):** {{risk levels}}
- **Risk statuses (`vocab.risk_status`):** {{risk statuses}}
- **Rating rule:** {{rating rule}}

## Response types
<!-- How the project responds to identified risks (from the user or house rules). Write "not recorded" when none is given. -->
- {{response type}}

## Thresholds and escalation
<!-- What risk rating, age or trigger escalates a risk and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often risks are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
