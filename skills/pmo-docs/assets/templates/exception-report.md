---
title: "Exception report - {{title}}"
type: exception-report
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Current position
    columns: [Measure, Figure]
---

<!-- Reads: tasks, budget, risks, issues, changes -->
<!-- One exception report raises a forecast breach of a tolerance to the people above the project manager. {{title}} names the exception. Follows PRINCE2 names. No register field holds tolerances: the user gives them. Never invent a name, figure, date or threshold: write "not recorded" in prose, "not set" in table cells ("not provided" for missing budget figures), and list gaps under Open questions. -->

# Exception report - {{title}}

**Date:** {{date}}

## Cause
<!-- What went wrong or is forecast to, and which tolerance (time, cost, scope, quality) it breaches, from the user and the registers, citing ids in backticks. Write "not recorded" for a tolerance the user did not give. -->
{{cause}}

## Current position
<!-- Pre-filled by generate.py from the registers as of the report date. Leave the script's rows unchanged; to change a figure, update the register first. -->
| Measure | Figure |
|---|---|
| {{measure}} | {{figure}} |

## Open risks
<!-- Pre-filled by generate.py: every open risk. Leave the script's rows unchanged. -->
| ID | Risk | Probability | Impact | Owner | Status |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{probability}} | {{impact}} | {{lead}} | {{status}} |

## Open issues
<!-- Pre-filled by generate.py: every open issue. Leave the script's rows unchanged. -->
| ID | Issue | Severity | Owner | Status |
|---|---|---|---|---|
| `{{id}}` | {{title}} | {{severity}} | {{lead}} | {{status}} |

## Options
<!-- One to three options, each with its effect on time, cost, scope, quality and risk, from the registers and the user. Never invent a figure. -->
- {{option}}

## Recommendation
<!-- A proposal only: which option and why, with the reasons from the tables above. The people named under Decision decide; never record a decision. -->
{{recommendation}}

## Decision
<!-- Left blank for the people who decide. Never decide or sign for a person. -->
| Decision | Decided by | Date | Signature |
|---|---|---|---|
| | | | |

## Open questions
- {{question}}
