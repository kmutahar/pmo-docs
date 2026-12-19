---
type: llm
focus:
  source: file
  path: pmo/documents/2026-03 - Release notes.md
---

The draft release notes satisfy all of the following:
1. Splits the mixed commit `8a2c4e6` across `## New` (the CSV export feature) and `## Fixed` (the date filter fix), keeping `8a2c4e6` on both lines.
2. Places the single-purpose chore commit `3c5e7a9` only under `## Internal`.
3. Includes a `## Corrections` section recording the 2026-02 export file name correction (`report.csv` to `export.csv`).
4. Keeps `status: draft` and `covers_from`/`covers_to` set to the given full SHAs.
