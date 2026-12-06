---
type: llm
weight: 2
focus: {source: file, path: pmo/documents/2026-03 - Delivery report.md}
---

The March 2026 delivery report (`pmo/documents/2026-03 - Delivery report.md`) is a draft for "Acme Portal" (as of 2026-03-15) that matches the Acme registers:

- Front matter has `type: delivery-report`, `status: draft`, and `period: 2026-03` (quoted or plain).
- The Summary numbers are Planned 4, Delivered 1 (25%), Dropped 0, Carried over 3, with `T-003` "Write API outline" as the delivered task and `T-001`, `T-002` and `T-004` carried over.
- Milestones lists `M-001` "Staging ready" (in-progress, due 2026-03-20) and does not list `M-002` (its period is 2026-04).
- Deliverables may list goals `GL-001` (in-progress, not delivered) and `GL-002` (done, delivered), and tests `TST-001` (passed 2026-03-06 on `T-003`) and `TST-002` (failed 2026-03-12 on `T-002`).
- Changes during the period holds `CR-001` "Add dark mode" as proposed (not approved or applied). `CR-002` was decided in February and is not a March change.
- Issues and risks may name open issues `I-001`, `I-002`, `I-003`, risk `R-001`, `I-004` (resolved in March, so not described as open), and `R-002` (closed 2026-03-01, so not described as open); no entry is invented.
- Lessons learned (if included) may list `LL-001` (applied), `LL-002` (open) and `LL-003` (open, proposed).
- Missing fields read `not set`, `not provided` or `not recorded`; Acme roster names (`Sam Example`, `Alice Example`, `Bob Example`, or slugs `sam`, `alice`, `bob`) and register dates (`2026-03-01`, `2026-03-06`, `2026-03-10`, `2026-03-12`, `2026-03-20`, `2026-03-25`) and register notes (such as `Staging passes smoke tests`, `waiting for budget`, `two more days`) are valid.
