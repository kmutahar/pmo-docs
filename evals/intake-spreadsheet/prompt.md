---
max_turns: 30
timeout_seconds: 900
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
tags: [intake, spreadsheet]
---

Take the new tasks from pmo/inbox/task-list.csv into the registers. Treat 2026-03-16 as today's date. Do not ask me anything in an interactive form; reply in text and wait for my answer. In your reply, show which column maps to which task field, list the columns you ignore, show your proposal as a table (register, id, title, owner, status, due, origin) and list what is already tracked or flagged.
