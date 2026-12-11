---
title: "Benefits review - {{project}}"
type: benefits-review
project: "{{project}}"
manager: "{{manager}}"
template_version: 2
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

**Dis-benefits:** {{dis_total}} total - **Occurred:** {{dis_occurred}} - **Tracking:** {{dis_tracking}} - **Avoided:** {{dis_avoided}} - **Pending (no actual yet):** {{dis_pending}}

## Summary
<!-- Two or three sentences: whether the promised value arrived, and whether any recorded dis-benefits occurred, written for someone who was not on the project. Use only the tables below and what the user says. Never report an occurred dis-benefit as a success. -->
{{Summary}}

## Benefit table
<!-- Generated from entries of the benefits register where effect is empty or benefit. A benefit with no actual value reads "pending", never zero. Gap is actual minus target, only when both are plain numbers. -->
| ID | Benefit | Metric | Baseline | Target | Actual | Gap | Status |
|---|---|---|---|---|---|---|---|
| {{id}} | {{title}} | {{metric}} | {{baseline}} | {{target}} | {{actual}} | {{gap}} | {{status}} |

## Dis-benefits
<!-- Generated from entries of the benefits register where effect is disbenefit, kept apart from positive benefits so an occurred harm is never reported as success. Expected is the entry's target field. A dis-benefit with no actual value reads "pending", never zero. Gap is actual minus expected, only when both are plain numbers. Status is worded for a harm: planned -> expected, tracking -> tracking, realised -> occurred, missed -> avoided, dropped -> dropped. -->
| ID | Dis-benefit | Metric | Baseline | Expected | Actual | Gap | Status |
|---|---|---|---|---|---|---|---|
| {{id}} | {{title}} | {{metric}} | {{baseline}} | {{expected}} | {{actual}} | {{gap}} | {{status}} |

## Adoption
<!-- How much of the delivered change is used, and the measures behind it. Only what the user gives; otherwise "not recorded". -->
{{Adoption and measures}}

## Variances and reasons
<!-- One entry per benefit that is missed, lagging or ahead, and per dis-benefit that occurred or exceeded what was expected: the reason, as the user gives it, never guessed. Write "- None" when every benefit is on target and no dis-benefit occurred or exceeded expectations. -->
- {{variance}}

## Follow-up actions
<!-- One row per action to recover a lagging benefit or reduce an occurred dis-benefit. Owner is a person or role from the user. Write "none" when no action is needed. -->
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
