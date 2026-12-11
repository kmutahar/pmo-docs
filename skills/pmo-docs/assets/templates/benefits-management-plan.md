---
title: "Benefits management plan - {{project}}"
type: benefits-management-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Benefits
    columns: [Metric, Owner]
---

<!-- Reads: benefits, objectives, risks, assumptions -->
<!-- Drafted after the business case is approved and before delivery starts. Use only the registers and what the user states; never invent a name, figure, date, threshold or frequency: write "not recorded" in prose or "not set" in table cells, and list gaps under Open questions. -->

# Benefits management plan - {{project}}

## Summary
<!-- Two or three sentences: the value the project is expected to deliver, how it will be tracked and who owns realisation. Use only the registers and what the user states; write "not recorded" when none is given. -->
{{summary}}

## Strategic alignment
<!-- How the planned benefits support the entries in the objectives register (cite objective ids, titles and targets, and which benefits serve each). Write "not recorded" when no objectives are recorded. -->
- {{alignment}}

## Benefits
<!-- One row per positive benefit in the benefits register (entries where effect is empty or benefit; dis-benefits go in the Dis-benefits section below). Copy id, title, kind, metric, baseline, target and owner from the register; write "not set" for any missing cell and list missing metrics or owners under Open questions. Keep one row reading "None" when no positive benefits are recorded. -->
| ID | Benefit | Kind | Metric | Baseline | Target | Owner |
|---|---|---|---|---|---|---|
| {{id}} | {{title}} | {{kind}} | {{metric}} | {{baseline}} | {{target}} | {{lead}} |

## Measurement and review schedule
<!-- One row per benefit (and dis-benefit, if any) showing its review_date from the benefits register, plus the measurement method and data source from the user. Never invent a date, method, data source or review frequency; write "not set" when missing and list it under Open questions. Keep one row reading "None" when no benefits are recorded. -->
| Benefit | Review date | Method | Data source |
|---|---|---|---|
| {{id}} | {{review_date}} | {{method}} | {{data_source}} |

## Dependencies and assumptions
<!-- Assumptions from the assumptions register that affect whether the benefits are realised (cite ids and validate_by dates), plus any dependencies the user states. Write "not recorded" when none are given. -->
- {{dependency or assumption}}

## Dis-benefits
<!-- Entries from the benefits register with effect: disbenefit (cite id, title, metric, baseline, expected target and owner, plus any mitigation from the user). Kept apart from positive benefits so an expected harm is never grouped with promised value. Write "not recorded" when no dis-benefit entries exist. -->
- {{dis-benefit}}

## Risks to the benefits
<!-- Entries from the risks register that threaten benefit realisation (cite risk ids, owners and mitigations), plus any benefit-specific risks the user notes. Write "not recorded" when none apply. -->
- {{risk}}

## Ownership after handover and reporting
<!-- Who owns tracking and realising each benefit after the project closes and hands over to operations, how and how often benefits are reported, and when the post-close benefits-review document will be run. Use only what the user states; never invent a name, role, date or frequency: write "not recorded" when not given. -->
{{ownership and reporting}}

## Approval
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
