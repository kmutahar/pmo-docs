---
title: "Quality plan - {{project}}"
type: quality-plan
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Deliverable acceptance criteria
    columns: [Acceptance, Accepted by]
  - kind: required_cells
    section: Requirements and tests
    columns: [Tests]
---

<!-- Reads: requirements, tests, environments, goals -->
<!-- Also reads, as prose: the definition of done in SKILL.md and the project's house rules (the paths.house_rules key). -->

# Quality plan - {{project}}

## Quality standards
<!-- The standards, conventions and quality targets the work is held to. Only what the user, the house rules or a requirement of kind quality says; write "not recorded" when none is given. -->
- {{standard}}

## Review gates
<!-- Where work is reviewed before it moves on, from the user. One row per gate; write "not recorded" when none is given. -->
| Gate | When | Reviewer | Passes when |
|---|---|---|---|
| {{gate}} | {{when}} | {{reviewer}} | {{criterion}} |

## Test levels
<!-- One row per test kind in use in the tests register (the vocab.test_kind values). Count is the number of tests of that kind; Failing is how many are failed. Kinds with no tests are left out. -->
| Test kind | Tests | Failing | Purpose |
|---|---|---|---|
| {{kind}} | {{count}} | {{failing}} | {{purpose}} |

## Environments
<!-- One row per environment in the environments register. Names, kinds and roles only; never a credential, key or link with a password. -->
| Environment | Kind | Used for | Owner |
|---|---|---|---|
| {{id}} {{name}} | {{kind}} | {{used_for}} | {{lead}} |

## Deliverable acceptance criteria
<!-- One row per goal in the goals register, with its acceptance criterion and who accepts it. Write "not set" when the goal has none; never invent a criterion or an acceptor. -->
| Goal | Deliverable | Acceptance | Accepted by |
|---|---|---|---|
| {{id}} | {{title}} | {{acceptance}} | {{accepted_by}} |

## Requirements and tests
<!-- One row per requirement. Tests lists the ids of the tests linked to it (a test's requirement field); write "none" when it has no test, and list those requirements under Open questions. -->
| Requirement | Title | Tests |
|---|---|---|
| {{id}} | {{title}} | {{tests}} |

## Definition of done
<!-- The definition of done from SKILL.md, then any additions from the project's house rules. Do not restate the rules from memory; copy their meaning. -->
- {{rule}}

## Open questions
- {{question}}
