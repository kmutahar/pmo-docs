---
title: "Configuration management plan - {{project}}"
type: configuration-management-plan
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

<!-- Reads: environments -->
<!-- Names, branches and environment roles only; never include a credential, secret value or link with a password. -->

# Configuration management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How code, configuration, registers and documents are versioned, baselined and kept traceable, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in configuration management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the environments register and its rendered view (and any repository records the user names). Never include credentials or secret values. -->
- {{record}}

## What is under version control
<!-- Repositories, configuration files, registers, templates and documents held under version control (and what is excluded, such as secrets or local files), from the user and house rules. Write "not recorded" when none is given. -->
- {{versioned item}}

## Naming and versions
<!-- Naming conventions for branches, tags, releases, environments and document versions, from the user and house rules. Write "not recorded" when none is given. -->
- {{naming rule}}

## Which copy is current
<!-- How to tell which copy of code, configuration or a finished document is current (branches, environments, published copies and source_hashes), from the user, environments register and house rules. Write "not recorded" when none is given. -->
{{current copy rule}}

## Thresholds and escalation
<!-- What drift, unapproved change or broken baseline escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often configuration baselines and audits are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
