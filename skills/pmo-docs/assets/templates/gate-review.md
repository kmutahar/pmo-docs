---
title: "Gate review - {{title}}"
type: gate-review
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Milestones
    columns: [Milestone, Status]
---

<!-- Reads: milestones, tasks, budget, risks, issues -->
<!-- One gate review closes a single delivery stage (window from --from/--to or --milestone) and doubles as the end-stage report through "Stage results". {{title}} names that stage. Follows PRINCE2 names. The agent proposes; the decision is for the people named under Decision. Never invent a name, figure, date or threshold: write "not recorded" in prose, "not set" in table cells ("not provided" for missing budget figures), and list gaps under Open questions. -->

# Gate review - {{title}}

**Stage dates:** {{start}} to {{end}}
**End milestone:** {{milestone}}

## Stage results
<!-- Pre-filled by generate.py from the registers: counts of milestones and tasks due in the stage and the budget lines of its months. Leave the script's rows unchanged; to change a figure, update the register first. -->
| Measure | Figure |
|---|---|
| {{measure}} | {{figure}} |

## Milestones
<!-- Pre-filled by generate.py: milestones due within the stage window. Leave the script's rows unchanged. -->
| ID | Milestone | Due | Exit criteria | Status |
|---|---|---|---|---|
| `{{id}}` | {{title}} | {{due}} | {{exit_criteria}} | {{status}} |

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

## Achievements and gaps
<!-- What the stage delivered and what it did not, in words, from the Stage results, Milestones and the user. Cite ids in backticks. Write "not recorded" when nothing is given. -->
{{achievements and gaps}}

## Options
<!-- One to three options for what happens next (for example proceed, proceed with conditions, stop or re-plan), each with its effect on time, cost and risk, from the registers and the user. Never invent a figure. -->
- {{option}}

## Recommendation
<!-- A proposal only: Go, Conditional Go or Hold, with the reasons from the tables above and any conditions. The people named under Decision decide; never record a decision. -->
{{recommendation}}

## Decision
<!-- Left blank for the people who decide. Never decide or sign for a person. -->
| Decision (Go, Conditional Go or Hold) | Decided by | Date | Signature |
|---|---|---|---|
| | | | |

## Open questions
- {{question}}
