---
title: "RACI matrix - {{project}}"
type: raci-matrix
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: raci
    section: Matrix
---

<!-- Reads: raci, roster, goals, milestones, stakeholders -->

# RACI matrix - {{project}}

**Deliverables:** {{total}} - **Roles:** {{roles}}

## Legend
- **R** (Responsible): does the work (at least one per deliverable)
- **A** (Accountable): approves and owns the outcome (exactly one per deliverable)
- **C** (Consulted): gives input before the work is done
- **I** (Informed): updated on progress and decisions

## Matrix
<!-- One row per deliverable, one column per roster person or role; cells hold R, A, C, I, combinations like R/A, or blank. -->
| Deliverable | {{role}} |
|---|---|
| {{deliverable}} | {{R/A/C/I}} |

## Notes
- {{note}}

## Open questions
- {{question}}
