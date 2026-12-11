---
title: "Procurement management plan - {{project}}"
type: procurement-management-plan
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

<!-- Reads: vendors, budget -->
<!-- Link to the vendors view instead of repeating the vendors table here. Never include contract copies, credentials or personal contact details. -->

# Procurement management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How external goods and services are sourced, contracted and monitored, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in procurement management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the vendors and budget registers and a relative Markdown link to the vendors view (pmo/views/vendors.md). Never repeat the vendors table here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Choosing a supplier
<!-- Selection criteria, evaluation steps and approval rules for choosing a vendor, from the user and house rules. Write "not recorded" when none is given. -->
{{supplier selection}}

## Contract kinds
<!-- Contract types the project uses (such as fixed-price or time-and-materials, only when the user names them). Contract references live in vendors.contract_ref; contract copies stay out. Write "not recorded" when none is given. -->
- {{contract kind}}

## Following renewals
<!-- How contract end and renewal dates are tracked in the vendors register and checked with overdue.py, from the user and house rules. Never invent a lead time; write "not recorded" when none is given. -->
{{renewal tracking}}

## Thresholds and escalation
<!-- What spend limit, vendor delay or renewal risk escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often vendor performance and procurement spend are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
