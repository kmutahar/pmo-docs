---
title: "Lessons learned - {{project}}"
type: lessons-learned
project: "{{project}}"
manager: "{{manager}}"
template_version: 1
status: draft
last_updated: "{{date}}"
checks:
  - kind: required_cells
    section: Follow-ups still open
    columns: [Recommendation, Owner]
---

<!-- Reads: lessons, issues, changes -->

# Lessons learned - {{project}}

**Lessons:** {{total}} total - **Open:** {{open}} - **Closed:** {{closed}} - **Categories:** {{categories}}

## What went well
<!-- Synthesize the practices worth repeating on future projects, written for someone who was not on this project. Draw from the lessons register and, when present, retrospective documents, issues and changes. -->
- {{item}}

## What to change next time
<!-- Rank the most impactful changes for future projects, citing lesson ids where they apply. -->
- {{item}}

## Lessons by category
<!-- Generated from the lessons register, grouped in vocab.lesson_category order. -->
### {{category}}
| ID | Phase | Summary | Root cause | Recommendation | Owner | Status |
|---|---|---|---|---|---|---|
| {{id}} | {{phase}} | {{summary}} | {{root_cause}} | {{recommendation}} | {{lead}} | {{status}} |

## Patterns that repeated
<!-- Cross-cutting themes across categories, phases or periods (referencing lesson ids, and optionally retrospective documents, issues or changes). Write "- None" when none repeated. -->
- {{pattern}}

## Follow-ups still open
<!-- Generated from open entries of the lessons register (status not in closed). -->
| ID | Category | Recommendation | Owner |
|---|---|---|---|
| {{id}} | {{category}} | {{recommendation}} | {{lead}} |

## Open questions
- {{question}}
