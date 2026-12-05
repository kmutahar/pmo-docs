---
title: "Feasibility study - {{project}}"
type: feasibility-study
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Assessment
    columns: [Approach, Technical, Operational, Financial, Legal and compliance, Schedule]
  - kind: equal_count
    rows_in: Assessment
    headings_in: Candidate approaches
    level: 3
---

<!-- Reads: objectives, assumptions, risks -->
<!-- Shows whether an approach is possible. The investment case and sign-off belong in the business case. -->

# Feasibility study - {{project}}

## Question being answered
{{Question}}

## Candidate approaches
<!-- At least two, one may be "Do nothing". One level-3 heading per approach, with a short description. -->

### {{approach}}
{{Description}}

## Assessment
<!-- One row per approach. Each cell is a rating (high, medium, low or not assessed) and a one-line reason. -->
| Approach | Technical | Operational | Financial | Legal and compliance | Schedule |
|---|---|---|---|---|---|
| {{approach}} | {{rating}} | {{rating}} | {{rating}} | {{rating}} | {{rating}} |

## Risks and unknowns
- {{risk or unknown}}

## Recommendation
{{Recommendation and reason}}

## Open questions
- {{question}}
