---
title: "Cost management plan - {{project}}"
type: cost-management-plan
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

<!-- Reads: budget -->
<!-- Quotes vocab.budget_category, project.currency, project.exchange_rates and project.rag_amber_budget_over_percent from the project config. Link to budget-report instead of repeating its tables here. -->

# Cost management plan - {{project}}

## Purpose and scope
<!-- What this plan governs and what falls outside it, from the user and house rules. Write "not recorded" when none is given. -->
{{purpose and scope}}

## Approach
<!-- How costs are estimated, approved, tracked and controlled, from the user and house rules. Write "not recorded" when none is given. -->
{{approach}}

## Roles and responsibilities
<!-- One row per role involved in cost management. Use names from the roster; write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Records used
<!-- List the budget register, its rendered view and a relative Markdown link to budget-report. Never repeat the budget report tables here. Link only a file that exists; otherwise name the document in plain text. -->
- {{record}}

## Estimating (low, medium, high)
<!-- How the budget register's low, medium and high estimates are produced and when approved amounts replace them, from the user and house rules. Write "not recorded" when none is given. -->
{{estimating rules}}

## Categories
<!-- Quote vocab.budget_category from the effective config and note how lines are assigned to categories. Write "not recorded" for any rule not given. -->
- **Budget categories (`vocab.budget_category`):** {{budget categories}}

## Currency
<!-- Quote project.currency and project.exchange_rates from the effective config, and note how per-row currency and rate work. Write "not set" when project.currency is empty or "none" when exchange_rates is empty. -->
- **Project currency (`project.currency`):** {{currency}}
- **Exchange rates (`project.exchange_rates`):** {{exchange rates}}

## Over-budget limit
<!-- Quote project.rag_amber_budget_over_percent from the effective config and state how forecast variance is flagged. Write "not recorded" for any rule not given. -->
- **Amber limit (`project.rag_amber_budget_over_percent`):** {{over budget percent}}
- **Rule:** {{over budget rule}}

## Thresholds and escalation
<!-- What cost variance or unbudgeted spend escalates and to whom, from the user or house rules. Never invent a threshold; write "not recorded" when none is given. -->
- {{threshold}}

## Reporting and review
<!-- How and how often costs and variances are reviewed and reported, from the user or house rules. Never invent a frequency; write "not recorded" when none is given. -->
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
