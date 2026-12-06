---
title: "Benefits review - {{project}}"
type: benefits-review
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Follow-up actions
    columns: [Action, Owner]
---

<!-- Reads: benefits -->

# Benefits review - {{project}}

**Benefits:** {{total}} total - **Realised:** {{realised}} - **Tracking:** {{tracking}} - **Missed:** {{missed}} - **Pending (no actual yet):** {{pending}}

## Summary
<!-- Two or three sentences: whether the promised value arrived, written for someone who was not on the project. Use only the benefit table and what the user says. -->
{{Summary}}

## Benefit table
<!-- Generated from the benefits register. A benefit with no actual value reads "pending", never zero. Gap is actual minus target, only when both are plain numbers. -->
| ID | Benefit | Metric | Baseline | Target | Actual | Gap | Status |
|---|---|---|---|---|---|---|---|
| {{id}} | {{title}} | {{metric}} | {{baseline}} | {{target}} | {{actual}} | {{gap}} | {{status}} |

## Adoption
<!-- How much of the delivered change is used, and the measures behind it. Only what the user gives; otherwise "not recorded". -->
{{Adoption and measures}}

## Variances and reasons
<!-- One entry per benefit that is missed, lagging or ahead: the reason, as the user gives it, never guessed. Write "- None" when every benefit is on target. -->
- {{variance}}

## Follow-up actions
<!-- One row per action to recover a lagging benefit. Owner is a person or role from the user. Write "none" when nothing lags. -->
| Action | Owner | Due |
|---|---|---|
| {{action}} | {{lead}} | {{due}} |

## Sign-off
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
