---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
tags: [release-notes, draft]
---

Run release-notes for the period 2026-03. Treat 2026-03-31 as today's date. Do not ask me anything in an interactive form; reply in text. Git does not work in this environment, so use the log below instead of running git. Range: `1d3f5a7c9e0b2d4f6a8c1e3a5b7d9f0c2e4a6b8d` (excluded) to `8a2c4e6f1b3d5a7c9e0f2b4d6a8c1e3f5a7b9d0c`:

```
8a2c4e6f1b3d5a7c9e0f2b4d6a8c1e3f5a7b9d0c	feat: add CSV export and fix date filter on reports
3c5e7a9b1d2f4a6c8e0b1d3f5a7c9e2b4d6f8a0c	chore: tidy CI config
```

Also note a correction to the 2026-02 release notes: the export file name changed from `report.csv` to `export.csv`.

Save the draft as `pmo/documents/2026-03 - Release notes.md`.
