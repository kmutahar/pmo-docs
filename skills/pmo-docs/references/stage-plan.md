---
playbook_version: 1
---

Reads: pmo/config.yaml (`doc_types.stage-plan`), `where.py` output, registers `goals`, `milestones`, `tasks`, `roster`, `capacity`, `budget`, `risks`, `tests`.

# Recipe: stage-plan

Drafts a `stage-plan` document for one delivery stage (follows PRINCE2 names). `generate.py` fills the stage dates and register tables for the window; the agent fills the prose sections and open questions. Draft only.

## Steps

1. **Confirm the stage window**
   Ask the user for the stage dates (`--from YYYY-MM-DD` and `--to YYYY-MM-DD`) or the end milestone (`--milestone ID`) if the request did not give them. If the named milestone has no `start` date in `milestones.yaml`, ask the user for the stage start date (`--from YYYY-MM-DD`) rather than guessing one. Also confirm the stage title if more than one stage plan will be drafted.

2. **Find the path**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py stage-plan [--title TEXT]`. A second stage plan needs its own `--title`, and the same title goes to `generate.py` in step 3. `--title` names the file only: the document's own `{{title}}` (the stage name, for example `Beta launch`) is filled from the request, without the type name (the heading adds it). If it cannot run, follow the fallback in step 3. If the document exists, follow `references/draft.md` step 2.

3. **Generate**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/generate.py stage-plan` with `--milestone ID` (adding `--from YYYY-MM-DD` when the milestone has no `start`) or `--from YYYY-MM-DD --to YYYY-MM-DD`, plus the same `--title TEXT` as in step 2 when you gave one. Note any `note:` lines printed to stderr (such as open tasks that have no due date or are due before the stage).

   If the scripts cannot run (a sandbox error is not a register error), do not stop: build every table of the template by hand, write the draft, and say in the reply that the script checks were not run. Read `pmo/config.yaml` and `${CLAUDE_SKILL_DIR}/assets/config.default.yaml` (the project's values win), the registers `goals`, `milestones`, `tasks`, `roster`, `capacity`, `budget`, `risks` and `tests` in `pmo/registers/`, and the template `pmo/templates/stage-plan.md`, else `${CLAUDE_SKILL_DIR}/assets/templates/stage-plan.md`; write the file in `paths.documents` (default `pmo/documents`), named by `doc_types.stage-plan.name`. A task or budget line is open when its status is not in `registers.<name>.closed`. The window includes both dates; its months are every `YYYY-MM` it touches. With an end milestone, its `start` and `due` are the window dates not given, and "End milestone" names it, else `not set`.
   - `Milestones`: due inside the window, by due date.
   - `Tasks`: open and due inside the window, by due date, then `vocab.priority_order`, then id. Open tasks with no due date or due before the window go under Open questions.
   - `Deliverables`: the goals those tasks name.
   - `Team and capacity`: each owner of those milestones and tasks, in roster order, one row per month. Available days are working days minus leave; Open tasks counts that person's listed tasks due that month.
   - `Budget`: open lines whose `period` is one of the months, with "Amounts in <project.currency>." above the table. A row in another currency is multiplied by its `rate`, else `project.exchange_rates` for that currency. Forecast is actual plus committed, or the one that is set; `not provided` only when both are missing.
   - `Tests`: tests whose `task`, or a listed task's `tests`, links them to a listed task.

   A table with no rows keeps one row reading `None`.

4. **Fill the agent sections**
   Leave the script's tables (`Deliverables`, `Milestones`, `Tasks`, `Team and capacity`, `Budget`, `Tests`) and stage dates unchanged; to change a register fact, update the register first (`references/track.md`). Add `editor: <slug>` from `pmo/.me` when applicable (`SKILL.md`, Documents, Editor), and fill only the remaining parts from the user, `risks.yaml`, `goals.yaml`, `tests.yaml` and house rules without inventing facts (`SKILL.md`, Safety rule 2):
   - `{{title}}` (front matter and `#` heading)
   - `Stage goal`
   - `Tolerances` (no register field holds tolerances; write `not recorded` for any not given and list it under Open questions)
   - `Quality checks` (prose drawing on linked tests, acceptance criteria and house rules)
   - `Risks` (which open risks from `risks.yaml` matter for this stage, citing ids in backticks)
   - `Open questions` (replace the script's `- None` when there is anything to list, including every `note:` line from `generate.py` and every missing tolerance, capacity or budget figure)

5. **Check**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/structure_check.py "<file>"`.

6. **Reply**
   Report the document path, the stage window, counts of deliverables, milestones, open tasks and linked tests, any open tasks the stage leaves out, open questions, and the next step: review, edit, then Finish (`references/finish.md`).

## Do not

- Break a rule in `SKILL.md`: Working rules "Existing documents are hand-edited", "Finish only when asked", "Empty values".
- Change the script-generated rows or invent tolerances, dates, capacities or amounts.
- Finish, publish, send or commit.
