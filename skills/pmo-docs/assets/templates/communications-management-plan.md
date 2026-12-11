---
title: "Communications management plan - {{project}}"
type: communications-management-plan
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

<!-- Reads: stakeholders, roster -->
<!-- Quotes project.week_start from the project config. Link to stakeholder-plan instead of repeating its tables here. -->

# Communications management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How project information is shared across the team and stakeholders, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in project communications. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the stakeholders and roster registers, their rendered views and a relative Markdown link to stakeholder-plan. Never repeat the stakeholder plan tables here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Meetings
<!-- Recurring governance and sync meetings (purpose, audience, inputs and outputs), from the user or house rules. Never invent a cadence; write "not recorded" when none is given. -->
- {{meeting}}

## Report rhythm
<!-- Which reports are produced and when they align to the working week: quote project.week_start from the effective config, and list only rhythms from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
- **Week start (`project.week_start`):** {{week start}}
- **Reports:** {{report rhythm}}

## Channels
<!-- Approved communication channels (channel names or roles only, never personal emails or phone numbers), from the stakeholders register, user or house rules. Write "not recorded" when none is given. -->
- {{channel}}

## Thresholds and escalation
<!-- What communication gap, missed update or urgent issue escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often this plan and communication effectiveness are reviewed, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
