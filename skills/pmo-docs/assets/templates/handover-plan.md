---
title: "Handover plan - {{project}}"
type: handover-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Deliverables custody
    columns: [Custodian team, Accepted]
---

<!-- Reads: tasks, goals, environments, roster, teams, permissions -->

# Handover plan - {{project}}

## Summary
<!-- One paragraph: what passes to operations, to whom, and when. Use only what the registers and the user say. -->
{{What is handed over, to whom, by when}}

## Deliverables custody
<!-- One row per deliverable (accepted goals and finished deliverable tasks). Custodian team is the team that takes it over, from the user. Accepted is yes or no, never blank: no until operations has accepted it. -->
| Deliverable | Custodian team | Location | Accepted |
|---|---|---|---|
| {{id}} {{title}} | {{custodian}} | {{location}} | {{accepted}} |

## Runbooks and technical documents
<!-- One row per runbook or technical document operations needs. Status is ready, in progress or missing. Missing goes to Open questions. -->
| Document | Location | Status |
|---|---|---|
| {{document}} | {{location}} | {{status}} |

## Training and support readiness
<!-- User and support training. Done is yes, no or not recorded, from the user. -->
| Audience | Training | Done | Date |
|---|---|---|---|
| {{audience}} | {{training}} | {{done}} | {{date}} |

## Support model and escalation
<!-- Roles and teams only, never personal contact details. -->
| Level | Role or team | Hours | Escalates to |
|---|---|---|---|
| {{level}} | {{role}} | {{hours}} | {{escalates_to}} |

## Hypercare
<!-- Dates and exit criteria are the user's; write "not recorded" when none is given. -->
- Start: {{start}}
- End: {{end}}
- Exit criteria: {{exit_criteria}}

## Environment and access ownership
<!-- One row per environment from the environments register. Names and roles only; never a credential, key or link with a password. -->
| Environment | Current owner role | New owner role | Access transferred |
|---|---|---|---|
| {{environment}} | {{current}} | {{new}} | {{transferred}} |

## Operations acceptance sign-off
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
