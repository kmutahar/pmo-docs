---
playbook_version: 1
---

Reads: pmo/config.yaml (doc_types.status-report), pmo/house-rules.md, `where.py` output, registers `tasks`, `milestones`, `risks`, `issues`, `changes`, `actions`, `decisions`, `teams`; the month's weekly status reports.

# Recipe: monthly-status

Run as `monthly-status [--period YYYY-MM]`. Produces a draft `status-report` for one month. Draft only.

## Steps

1. **Find the period and the paths**
   With no `--period`, use the current month. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py status-report [YYYY-MM]`. Read the `window` line (`YYYY-MM-DD..YYYY-MM-DD`) from its output. If the document exists, follow `references/draft.md` step 2.


2. **Do the weekly steps**
   Follow `references/weekly-status.md` steps 2 and 4 with the window set to the whole month (to today when the month is still running). Without the generator, step 4 below counts, computes and sets the RAG as its step 6 says. The previous report is the one for the month before.
   Tasks carried over by `month-start` belong to the new month; earlier-period done tasks stay on the one history line.

3. **Add the monthly view** to the matching sections of the template, with no new sections:
   - Trend: the done and total figures of the month's weekly reports, as one line in Summary.
   - Progress by priority: one row per priority level; in each Comment, the main change since the previous report.
   - Goals, in Summary: one line per active goal in the period, saying whether its output was delivered and its acceptance criteria were met.
   - Milestones: each milestone due in the month, with its result.
   - Decisions and changes: approved changes and decisions dated in the month.
   - Risks and issues (changes since last report): opened, closed and still open in the month.
   - Trend: a table of task, risk, issue and action counts per status from the snapshots dated in the month (up to the as-of date); with fewer than two, one `None` row.
   - Forecast, as one line in Summary: tasks still open against the weeks left, flagged when the open count is more than the pace of recent weeks would finish. Label it an estimate and give the method in Notes on data.

4. **Draft**
   If `doc_types.status-report.generator` is `true`, run `python3 ${CLAUDE_SKILL_DIR}/scripts/generate.py status-report [YYYY-MM]` and fill only what was left (prose, {{comment}}-style cells, agent sections). Otherwise fill the template and write it to the path from step 1 (`references/draft.md` steps 4 to 8). The generator's numbers and RAG are the result: do not recount them by hand.


5. **Reply**
   As in `references/weekly-status.md`. If the month has ended, suggest the next steps: draft `delivery-report`, then `retrospective`, then run `month-start`.

## Do not

- Change a status from git history.
- Finish, publish, send or commit.
