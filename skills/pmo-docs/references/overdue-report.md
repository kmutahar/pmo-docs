---
playbook_version: 1
---

Reads: pmo/config.yaml (doc_types.overdue-report, project.overdue_after_days), `where.py` output, `overdue.py` output, registers `tasks`, `milestones`, `actions`, `risks`, `issues`, `vendors` (when present), `roster`.

# Recipe: overdue-report

Run as `overdue-report [--as-of YYYY-MM-DD]`. Produces a draft `overdue-report` for the current month (one file per month, so a second run refreshes it as `references/draft.md` step 2 says). Draft only.

## Steps

1. **Find the path**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py overdue-report [--as-of YYYY-MM-DD]`. If it cannot run, follow the fallback in step 2.

2. **Validate and collect**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/render_views.py --check`, then `python3 ${CLAUDE_SKILL_DIR}/scripts/overdue.py [--as-of YYYY-MM-DD]`. Stop on register errors.
   If the scripts cannot run (a sandbox error is not a register error), do not stop: build every table of the template by hand, then write the draft as step 3 says, and say in the reply that the script checks were not run. A script failure is never a reason to skip the draft or a table. Read all of these: `pmo/config.yaml` and `${CLAUDE_SKILL_DIR}/assets/config.default.yaml` (the project's values win), the registers `tasks`, `actions`, `milestones`, `issues`, `risks`, `vendors` (when present) and `roster` in `pmo/registers/`, and the template `pmo/templates/overdue-report.md`, else `${CLAUDE_SKILL_DIR}/assets/templates/overdue-report.md`. An entry is open when its status is not in that register's `registers.<name>.closed` list. Use the as-of date as today. Overdue tasks and open actions past due: open, due before the as-of date; days late is the as-of date minus the due date. Milestones: open, due on or before the as-of date plus 14 days. Blocked tasks: open, status in `registers.tasks.blocked`, or listing in `depends_on` an open task or in `dependency` an open `dependencies` entry (not closed per `registers.<name>.closed`); the Waiting on column names those ids. Tasks with no due date: open tasks with no `due`. Vendors: open entries whose `renewal` or `end` is on or before the as-of date plus 14 days. Count open issues and open risks. Risks and issues open past the limit: only when `project.overdue_after_days` is set, the open ones whose `raised` date is more than that many days before the as-of date, oldest first. Write the draft in `paths.documents` (default `pmo/documents`), named by `doc_types.overdue-report.name` with `{period}` as the as-of month (`YYYY-MM`).

3. **Draft**
   Put the tool's tables (or the ones built by hand in step 2) into the template section by section and add nothing beside them except to replace each owner slug with the roster name (`references/draft.md` steps 4 to 8). Open tasks with no due date go in "Tasks with no due date", and the count goes in Open questions. "Vendor renewals and contract ends" takes the tool's vendor table; when the tool prints none (no vendors register or no dates in range), keep the header and add one row: None. "Risks and issues open past the limit" follows the same rule.
   If most open tasks have no due date, say so first and recommend setting dates for the most urgent priority with the user (`references/track.md`). Never infer a date.

4. **Suggest next steps**
   At most five, each naming an id, a person and what to ask them ("ask <owner name> whether `T-004` is unblocked"). For a risk, the step is its mitigation.

5. **Reply**
   Path, the counts (overdue, undated), the three most urgent items and the recommended action. The user says when it is ready to Finish.

## Do not

- Infer a due date or change a status.
- Finish, publish, send or commit.
