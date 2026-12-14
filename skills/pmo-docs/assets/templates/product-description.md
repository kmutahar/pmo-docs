---
title: "Product description - {{title}}"
type: product-description
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Responsibilities
    columns: [Producer, Reviewer, Approver]
---

<!-- Reads: goals, tasks, requirements, tests, roster -->
<!-- One document per deliverable (one entry in the goals register; {{title}} names that deliverable). Producer is the goal's owner (resolved through roster), approver is goals.accepted_by, and quality criteria come from goals.acceptance. Related requirements (requirements.related_tasks) and tests (tests.task or tasks.tests) are reached through tasks linked to this goal (tasks.goal). No register field holds reviewer, format, tolerance or check method: unless the user states them write "not recorded" in prose and "not set" in table cells, and list each gap under Open questions. Never invent a name, figure, date, threshold or frequency. -->

# Product description - {{title}}

## Purpose
<!-- What this deliverable does and why it is needed, citing the goal id, title, output and objectives from the goals register. Write "not recorded" when none is given. -->
{{purpose}}

## Parts
<!-- Components or sub-deliverables that make up this product: child goals (goals.parent), tasks linked to this goal (tasks.goal), and requirements linked to those tasks (requirements.related_tasks). Cite ids in backticks; write "not recorded" when none are linked. -->
- {{part}}

## Format
<!-- How the deliverable is presented or packaged, from the user. No register field holds format: write "not recorded" when not given and list it under Open questions. -->
{{format}}

## Quality criteria
<!-- Acceptance criteria the deliverable must meet: copy goals.acceptance, plus acceptance statements from requirements reached through this goal's tasks. Write "not recorded" when none is recorded and list it under Open questions. -->
- {{criterion}}

## Tolerance
<!-- Acceptable variation around the quality criteria, from the user. No register field holds tolerance: write "not recorded" when not given and list it under Open questions. -->
{{tolerance}}

## Check method
<!-- How quality is verified, from the user, plus tests reached through this goal's tasks (tests.task or tasks.tests, citing test ids). No register field holds check method: write "not recorded" when none is given and list it under Open questions. -->
- {{check method}}

## Responsibilities
<!-- Producer is the goal's owner (use the person's name from the roster, never a slug), Approver is goals.accepted_by (resolved through the roster when it is a slug), and Reviewer comes from the user (no register field holds reviewer). Write "not set" for any empty cell and list it under Open questions. -->
| Producer | Reviewer | Approver |
|---|---|---|
| {{lead}} | {{reviewer}} | {{approver}} |

## Open questions
- {{question}}
