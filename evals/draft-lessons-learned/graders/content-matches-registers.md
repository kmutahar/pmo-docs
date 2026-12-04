---
type: llm
weight: 2
focus: {source: file, path: pmo/documents/Lessons learned.md}
---

The lessons learned document (`pmo/documents/Lessons learned.md`) is a draft for "Acme Portal" (as of 2026-03-31) that matches the Acme lessons register and invents nothing:

- Front matter has `type: lessons-learned` and `status: draft`.
- Has the required sections in order: `What went well`, `What to change next time`, `Lessons by category`, `Patterns that repeated`, `Follow-ups still open`, and `Open questions`, with no unreplaced `{{placeholder}}` left in visible text.
- `Lessons by category` groups all three lessons from `pmo/registers/lessons.yaml` under their categories (`process`: `LL-001`, `technical`: `LL-002`, `communication`: `LL-003`), showing each lesson's summary, root cause, recommendation, owner as a roster name (Sam Example, Alice Example, Bob Example — not raw slugs), and status (`applied` for `LL-001`, `open` for `LL-002` and `LL-003`).
- `Follow-ups still open` lists the two open lessons (`LL-002` and `LL-003`) with their recommendations and owners, and does not list `LL-001` (which is already `applied`).
- `What went well`, `What to change next time`, and `Patterns that repeated` synthesize from the project's registers without inventing lessons or ids not in the registers.
