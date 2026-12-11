---
title: "Business case - {{project}}"
type: business-case
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Expected benefits
    columns: [Measure]
---

<!-- Reads: objectives, budget, risks -->
<!-- The investment justification. Costs and benefits come only from the registers or the user; never invent a figure: write "not set" and add an open question. -->

# Business case - {{project}}

## Problem or opportunity
{{Problem or opportunity}}

## Options considered
<!-- One level-3 heading per option. Keep the heading exactly "### Do nothing"; also consider building in-house, buying and partnering. -->

### Do nothing
{{What happens if nothing is done}}

### {{option}}
{{Description}}

## Cost summary
| Item | One-off | Running |
|---|---|---|
| {{item}} | {{one-off}} | {{running}} |

## Expected benefits
<!-- Financial and not financial, each with a measure. Leave out entries with effect: disbenefit; list those under costs or risks. -->
| Benefit | Kind | Measure |
|---|---|---|
| {{benefit}} | {{kind}} | {{measure}} |

## Return and payback
<!-- Compute only from given figures; otherwise "not set". -->
{{Return and payback}}

## Major risks
- {{risk}}

## Recommendation
{{Recommendation and reason}}

## Gate 0 sign-off
<!-- Left blank for the approver. Never sign for a person. Decision is Go or No-Go. -->
| Decision (Go / No-Go) | Approver role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
