---
title: "Go-live plan - {{project}}"
type: go-live-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Environments
    columns: [ID, Name, Owner, Status]
  - kind: required_cells
    section: Smoke verification steps
    columns: [ID, Test, Owner, Status]
---

<!-- Reads: environments, milestones, tasks, tests, roster -->
<!-- One go-live plan sets out the cutover sequence, freeze window, go/no-go readiness checklist, rollback criteria and trigger, smoke verification steps and launch communications for a release or production cutover. Pre-filled tables come from the registers; never invent dates, owners, cutover steps, rollback triggers or credentials (write "not recorded" or "not set" and list gaps under Open questions). -->

# Go-live plan - {{project}}

**Date:** {{date}}

## Environments
<!-- Pre-filled by generate.py: every environment from the environments register. Names, locations and owners only; never a credential, key or link with a password. Leave the script's rows unchanged. -->
| ID | Name | Kind | Location | Deploy | Owner | Status |
|---|---|---|---|---|---|---|
| `{{id}}` | {{name}} | {{kind}} | {{location}} | {{deploy}} | {{lead}} | {{status}} |

## Milestones
<!-- Pre-filled by generate.py: every milestone from the milestones register. Leave the script's rows unchanged. -->
| ID | Milestone | Due | Owner | Status | Exit criteria |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{due}} | {{lead}} | {{status}} | {{exit_criteria}} |

## Open and blocking tasks
<!-- Pre-filled by generate.py: open tasks (blocked first, then by priority, due date and id). Leave the script's rows unchanged. -->
| ID | Task | Owner | Priority | Due | Status | Depends on |
|---|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{lead}} | {{priority}} | {{due}} | {{status}} | {{depends}} |

## Freeze window
<!-- Code and change freeze dates, scope and exceptions from the user. Write "not recorded" for any item not given. -->
**Start:** {{start}}
**End:** {{end}}
**Scope:** {{scope}}
**Exceptions:** {{exceptions}}

## Go/no-go readiness checklist
<!-- Readiness checks to verify before cutover, drawing on the open tasks, milestones and tests above plus any user criteria. Never mark a check passed without evidence from the registers or the user. -->
| Check | Owner | Status | Evidence |
|---|---|---|---|
| {{check}} | {{lead}} | {{status}} | {{evidence}} |

## Cutover sequence
<!-- Ordered steps to switch to the new release, from the user and deployment notes in Environments. Write "not set" for any missing owner or timing. -->
| Step | Action | Owner | Timing | Verification |
|---|---|---|---|---|
| {{step}} | {{action}} | {{lead}} | {{timing}} | {{verification}} |

## Rollback criteria and trigger
<!-- Conditions that trigger a rollback and the action and owner for each, from the user. Write "not recorded" when none is given. -->
| Trigger | Action | Owner |
|---|---|---|
| {{trigger}} | {{action}} | {{lead}} |

## Smoke verification steps
<!-- Pre-filled by generate.py: smoke and acceptance tests from the tests register. Leave the script's rows unchanged; record new test results in tests.yaml first. -->
| ID | Test | Kind | Expected | Owner | Status |
|---|---|---|---|---|---|
| `{{id}}` | {{title}} | {{kind}} | {{expected}} | {{lead}} | {{status}} |

## Launch communications
<!-- Who is informed before, during and after go-live, using roles or channel names only (never personal contact details). -->
| Audience | Message | Channel | Owner | Timing |
|---|---|---|---|---|
| {{audience}} | {{message}} | {{channel}} | {{lead}} | {{timing}} |

## Open questions
<!-- Gaps to settle before go-live, including any note: lines from generate.py (blocked tasks, unpassed smoke or acceptance tests, missing freeze window or rollback criteria). -->
- {{question}}
