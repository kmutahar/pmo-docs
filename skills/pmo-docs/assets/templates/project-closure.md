---
title: "Project closure - {{project}}"
type: project-closure
project: "{{project}}"
manager: "{{manager}}"
template_version: 2
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Residual risks and issues
    columns: [Handed to]
---

<!-- Reads: objectives, goals, milestones, budget, changes, tasks, requirements, risks, issues, roster, environments -->

# Project closure - {{project}}

## Summary
<!-- One paragraph: the outcome against the charter and the closing date. Use only what the registers and the user say. -->
{{Outcome and closing date}}

## Objectives and goals
<!-- One row per objective (kind objective: result against its measure and target) and per goal (kind goal: result against its acceptance, signed off when accepted_on is set). Result is met, partly met, not met or not verified. Evidence is an id or a concrete reference, or "none yet". -->
| ID | Kind | Target or acceptance | Result | Evidence |
|---|---|---|---|---|
| {{id}} | {{kind}} | {{target}} | {{result}} | {{evidence}} |

## Schedule
<!-- One row per milestone. Planned is the milestone's due date. The milestones register holds no finish date: Final is the date the user gives, else "not recorded". Variance is Final minus Planned in days. -->
| Milestone | Planned | Final | Variance (days) |
|---|---|---|---|
| {{id}} {{title}} | {{planned}} | {{final}} | {{variance}} |

## Budget
<!-- One row per budget item. Estimate is the item's low to high range in its currency. Final spend is the row's `actual` when set, else the amount the user gives, else "not recorded". Variance is final spend minus the row's `approved`, only when both are known; never compute a variance from a figure that was not given. -->
| Item | Estimate | Final spend | Variance |
|---|---|---|---|
| {{item}} | {{estimate}} | {{final}} | {{variance}} |

## Changes
<!-- Approved or implemented change requests only, from the changes register. -->
| CR | Change | Decision | Date |
|---|---|---|---|
| {{id}} | {{title}} | {{status}} | {{date}} |

## Dropped or deferred
<!-- Dropped tasks and requirements, and work not finished. Disposition is dropped, or deferred with where it goes. Reason is the user's, never guessed. -->
| Item | Reason | Disposition |
|---|---|---|
| {{id}} {{title}} | {{reason}} | {{disposition}} |

## Residual risks and issues
<!-- Open risks and issues at closing. Handed to is the entry's `handed_to`; when it is empty, ask the user for the role or team that takes it over; a row with no one named stays "not assigned" and goes to Open questions. -->
| ID | Risk or issue | Status | Handed to |
|---|---|---|---|
| {{id}} | {{title}} | {{status}} | {{handed_to}} |

## Contract and vendor close-out
<!-- Only what the user gives; there is no vendors register. Write "not recorded" when nothing is given. -->
| Item | Status | Note |
|---|---|---|
| {{item}} | {{status}} | {{note}} |

## Team and environments
<!-- One row per roster person (released), per environment (retired or kept, with its owner role) and per `schedule` entry in `pmo/config.yaml` (stopped or paused). Every person, environment and scheduled run appears once. Date and status are the user's; never mark anyone released on your own. -->
| Person, environment or scheduled run | Released, retired, kept, stopped or paused | Date |
|---|---|---|
| {{name}} | {{status}} | {{date}} |

## Sign-off
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
