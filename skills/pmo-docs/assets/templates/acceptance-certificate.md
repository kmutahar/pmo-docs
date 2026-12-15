---
title: "Acceptance certificate - {{project}}"
type: acceptance-certificate
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Deliverables
    columns: [Goal, Acceptor, Accepted on]
---

<!-- Reads: goals -->
<!-- One acceptance certificate lists the deliverables the customer or sponsor accepts, with their acceptance criteria. The goals register is the only source: Acceptor (`accepted_by`) and Accepted on (`accepted_on`) are what the register holds, "not accepted" when no date is set. Never invent a name, date or criterion; list gaps under Open questions. -->

# Acceptance certificate - {{project}}

**Date:** {{date}}
**Goals accepted:** {{accepted}} of {{goals}}

## Deliverables
<!-- Pre-filled by generate.py: every goal with its output, acceptance criteria and recorded acceptance. Leave the script's rows unchanged; to record an acceptance, update goals.yaml first (references/track.md). -->
| ID | Goal | Output | Acceptance criteria | Acceptor | Accepted on | Status |
|---|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{output}} | {{acceptance}} | {{lead}} | {{accepted_on}} | {{status}} |

## Conditions and exceptions
<!-- Any condition attached to acceptance and any deliverable accepted with a known gap, only as the user states them, citing goal ids in backticks. Write "- None" when the user gives none. -->
- {{condition}}

## Sign-off
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date | Signature |
|---|---|---|---|
| | | | |

## Open questions
- {{question}}
