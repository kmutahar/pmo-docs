---
title: "Statement of work - {{title}}"
type: statement-of-work
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Deliverables
    columns: [Acceptance, Approver]
---

<!-- Reads: vendors, requirements, milestones, budget, goals -->
<!-- This document is a statement of work, not a legal contract. {{title}} is the vendor or the work, without the type name. The user names the vendor; if no vendor is named, ask before drafting. vendors.contract_ref may be shown, but contract terms stay out unless the user gives them. Only budget.vendor links a register entry to a vendor; confirm with the user which goals, requirements and milestones belong to this vendor's work. Never invent a name, figure, date, threshold or frequency: write "not recorded" in prose, "not set" in table cells ("not provided" for missing budget amounts), and list gaps under Open questions. -->

# Statement of work - {{title}}

## Purpose
<!-- Why this work is being placed with the named vendor, citing the vendor entry id and vendors.contract_ref if recorded. State explicitly that this statement of work is not a legal contract. Write "not recorded" for any unstated background. -->
{{purpose}}

## Scope in and out
<!-- What is in scope and what is out of scope for this vendor, drawing on confirmed goals and requirements plus what the user states. Write "not recorded" when none is given. -->
- {{scope item}}

## Deliverables
<!-- One row per deliverable in scope for this vendor (cite goal or requirement ids where they exist, copying goals.acceptance and goals.accepted_by when present). Write "not set" for any missing Acceptance or Approver and list it under Open questions. Keep one row reading "None" when no deliverables are recorded. -->
| Deliverable | Acceptance | Approver |
|---|---|---|
| {{deliverable}} | {{acceptance}} | {{approver}} |

## Schedule
<!-- Milestones from the milestones register that apply to this vendor's work, plus vendors.start, vendors.end and vendors.renewal if recorded. Never invent a date; write "not set" when missing and list it under Open questions. Keep one row reading "None" when no milestones are recorded. -->
| Milestone | Start | Due | Exit criteria |
|---|---|---|---|
| {{milestone}} | {{start}} | {{due}} | {{exit_criteria}} |

## Payment
<!-- Budget lines from the budget register where budget.vendor matches this vendor id (only budget.vendor links to a vendor), plus vendors.value and vendors.currency if recorded. Include payment milestones or terms only if the user states them; contract terms stay out unless the user gives them. Write "not provided" for missing amounts and "not recorded" for unstated terms. -->
- {{payment item}}

## Standards
<!-- Technical, quality, security or delivery standards the vendor's work must meet, from requirements (such as quality or constraint entries), house rules or the user. Write "not recorded" when none is given. -->
- {{standard}}

## Roles
<!-- Project-side roles (using names from the roster, such as vendors.owner) and vendor-side roles only as stated by the user (never personal contact details). Write "not set" when a role has no person yet and list it under Open questions. -->
| Role | Name | Responsibility |
|---|---|---|
| {{role}} | {{lead}} | {{responsibility}} |

## Changes
<!-- How changes to this statement of work are requested, assessed and approved (through a change-request document logged in the changes register), plus any vendor change rules the user gives. Write "not recorded" when approval rules are not stated. -->
{{change process}}

## Approval
<!-- Left blank for the people who sign. Never sign for a person. -->
| Name | Role | Date |
|---|---|---|
| | | |

## Open questions
- {{question}}
