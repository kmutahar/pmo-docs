---
title: "Stakeholder plan - {{project}}"
type: stakeholder-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Communication matrix
    columns: [Audience, Channel, Frequency, Owner]
---

<!-- Reads: stakeholders, roster -->

# Stakeholder plan - {{project}}

**Active stakeholders:** {{active}} ({{total}} total, {{inactive}} inactive)

## Stakeholder summary
<!-- Generated from the stakeholders register: active stakeholders grouped by influence and interest. -->
| ID | Stakeholder | Org | Role | Influence | Interest | Group | Owner |
|---|---|---|---|---|---|---|---|
| {{id}} | {{name}} | {{org}} | {{role}} | {{influence}} | {{interest}} | {{group}} | {{lead}} |

## Engagement approach
<!-- How each influence/interest group is engaged; replace each line with concrete actions or write "not recorded" when none apply. -->
- **Manage closely (high influence, high interest):** {{approach}}
- **Keep satisfied (high influence, lower interest):** {{approach}}
- **Keep informed (lower influence, high interest):** {{approach}}
- **Monitor (lower influence, lower interest):** {{approach}}

## Communication matrix
<!-- Generated audience rows from active stakeholders; fill in Message or document, and add any extra audiences. -->
| Audience | Message or document | Channel | Frequency | Owner |
|---|---|---|---|---|
| {{audience}} | {{message or document}} | {{channel}} | {{frequency}} | {{lead}} |

## Escalation path
<!-- Who resolves blocked decisions, missed SLAs or stakeholder disagreements, and in what order. -->
{{escalation path}}

## Open questions
- {{question}}
