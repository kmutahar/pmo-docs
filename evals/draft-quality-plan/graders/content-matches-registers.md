---
type: llm
weight: 2
focus: {source: file, path: pmo/documents/Quality plan.md}
---

The quality plan draft (`pmo/documents/Quality plan.md`) is a draft for "Acme Portal" that matches the Acme registers:

- Front matter has `type: quality-plan` and `status: draft`.
- Deliverable acceptance criteria has exactly one row per goal: `GL-001` Launch portal beta, output Beta site (acceptance `Ten users sign in`, accepted by `sam`) and `GL-002` Publish user guide, output Guide (acceptance `Guide reviewed`, accepted by `sam`). The Deliverable cell may hold the goal's title or its output; the acceptor may be shown as the slug `sam` or the roster name Sam Example. No other goal appears.
- Requirements and tests links `REQ-001` to `TST-002` and shows `REQ-002` with no test (`none` or similar), also named under Open questions. `TST-001` has no requirement, so it is not listed against either requirement.
- Test levels lists only the kind `acceptance` (two tests, one failed: `TST-002`); no other kind has a row with tests.
- Environments lists `ENV-001` Staging and `ENV-002` Production with their name and kind; an owner (Alice Example or `alice`) and a "Used for" cell (`not recorded` is fine) may also appear. No secret, variable value or credential appears.
- Quality standards and Review gates are written from what the registers hold, or read `not recorded`; no standard or gate is invented.
- Definition of done reflects the rule that a task is `done` only after QA is confirmed or no test evidence is recorded.
- No id other than `GL-001`, `GL-002`, `REQ-001`, `REQ-002`, `TST-001`, `TST-002`, `ENV-001`, `ENV-002` (and optionally tasks `T-001` to `T-004`, and issue `I-003`, which the tests register links to `TST-002`) appears, and no title, owner or date contradicts the registers.
