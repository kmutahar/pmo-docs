---
title: "Budget report - {{project}}"
type: budget-report
project: "{{project}}"
manager: "{{manager}}"
period: "{{period}}"
template_version: 1
status: draft
last_updated: "{{date}}"
---

<!-- Reads: budget, changes -->

# Budget report - {{project}}

**Period:** {{period}}

## Summary
<!-- RAG compares the forecast total with the approved total: green when it is not above, amber when up to project.rag_amber_budget_over_percent (default 10%) above, red when more above; "not set" when either total is missing. Amounts are in the project currency. -->
**RAG:** {{rag}} - forecast total {{forecast}} vs approved total {{approved}}

## Budget lines
<!-- One row per budget row that is not cancelled. Baseline is the medium estimate; forecast is actual plus committed; variance is forecast minus approved. A missing amount stays empty, never 0. -->
| ID | Item | Category | Baseline | Approved | Actual | Committed | Forecast | Variance |
|---|---|---|---|---|---|---|---|---|
| {{id}} | {{item}} | {{category}} | {{baseline}} | {{approved}} | {{actual}} | {{committed}} | {{forecast}} | {{variance}} |

## Variance by category
<!-- Sums of the budget lines per category; rows with no category are under "not set". A sum of no values stays empty. Variance is the sum of the lines' variances (lines with no variance add nothing), not the group's forecast minus its approved. -->
| Category | Baseline | Approved | Actual | Committed | Forecast | Variance |
|---|---|---|---|---|---|---|
| {{category}} | {{baseline}} | {{approved}} | {{actual}} | {{committed}} | {{forecast}} | {{variance}} |

## Variance by period
<!-- Sums of the budget lines per period (month); rows with no period are under "not set". A sum of no values stays empty. Variance is the sum of the lines' variances (lines with no variance add nothing), not the group's forecast minus its approved. -->
| Period | Baseline | Approved | Actual | Committed | Forecast | Variance |
|---|---|---|---|---|---|---|
| {{period}} | {{baseline}} | {{approved}} | {{actual}} | {{committed}} | {{forecast}} | {{variance}} |

## Over budget
<!-- Budget lines whose forecast is above the approved amount. -->
- `{{id}}` {{item}}: forecast {{forecast}} vs approved {{approved}}

## Changes affecting the budget
<!-- List the accepted change requests from the changes register whose impact touches cost, by id (`CR-001`), with what they change. Write "- None" when there are none. -->
- {{change}}

## Open questions
- {{question}}
