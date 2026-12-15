---
title: "Capacity plan - {{project}}"
type: capacity-plan
project: "{{project}}"
manager: "{{manager}}"
period: "{{period}}"
template_version: 2
status: draft
last_updated: "{{date}}"
---

<!-- Reads: capacity, tasks, roster -->

# Capacity plan - {{project}}

**Period:** {{period}}

## Capacity by person
<!-- One row per person with capacity or open tasks, plus "unassigned". Available days = working days minus leave. Estimated days = sum of `estimate_days` over the person's open tasks. Load = estimated days / available days. If working days or estimates are missing, write "not provided". -->
| Person | Working days | Leave | Available days | Open tasks | Estimated days | Tasks per available day | Load |
|---|---|---|---|---|---|---|---|
| {{lead}} | {{working_days}} | {{leave_days}} | {{available_days}} | {{open_tasks}} | {{estimated_days}} | {{tasks_per_day}} | {{load}} |

## Overloaded or at risk
<!-- First bullet states the rule used for the flag. -->
- {{item}}

## Recommendations
<!-- Name the task ids and people each move touches. -->
- {{item}}

## Open questions
- {{question}}
