---
playbook_version: 1
---

Reads: pmo/config.yaml (registers, vocab, project.stage, project.manager, schedule), `benefits`, `changes`, `decisions`, `actions`, `meetings`, `lessons`, `raci`, `roster`, `risks`, `assumptions`, `stakeholders` (when present), `where.py` output for the document being drafted.

# Govern

Change control, sign-off, definition of done, minutes, retrospectives, promoting a pre-project, project closure, handover plans, lessons learned, benefits reviews, the decision log. Consent and status rules are in `SKILL.md`; register edits follow `references/track.md`; documents are drafted by `references/draft.md`.

## Change request

Trigger: anything that changes the scope, priority, owner or date of committed work. When the user asked for something else (move a date, change an owner), say it needs a change request and ask before recording one. When the user asked for a change request, record it.

1. **Record it**
   Add a `CR-` entry to `changes` with `status: proposed`, `title`, `requested_by`, `date`, `description`, `impact` and `related_tasks` (`references/track.md`).
2. **Draft it**
   Draft `change-request` (`generate.py change-request --entry <CR-id> --as-of <date>` pre-fills the header table, `Change requested` and `Decision`, naming the file `<date> - Change request <CR-id>.md` so two requests of one day stay apart; pass `--title "Change request <CR-id>"` with `where.py` and at Finish). Fill `Reason`, `Impact` from the registers, one to three `Options considered` including "do not change", and `Recommendation`.
3. **Wait for the decision**
   The user, or the person they name, decides. Never mark a request approved or rejected yourself. When told the outcome: set `status`, `decided_by` and `decided_on`; add a `DEC-` entry with the request id in `related_change`; apply the change in the registers (a task the change adds gets the id in `related_change` too); then set the request to `implemented`.
4. **List stale documents**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/docs_audit.py`, name the finished documents it reports as stale, and offer to redraft them.
   A rejected request stays in the register.

## Gate review, exception report and acceptance certificate

Trigger: a stage ends (`gate-review`, also the end-stage report), a tolerance is forecast to be breached (`exception-report`), or the customer or sponsor accepts deliverables (`acceptance-certificate`). All three follow PRINCE2 names and are generated: `generate.py` fills every register figure and table, so never recount them. The agent writes only judgement text and proposes; people decide and sign.

1. **Gate review.** Get the stage window as for `stage-plan` (`--milestone ID`, or `--from` and `--to`; `references/stage-plan.md` step 1) and a stage name for `{{title}}`. Run `generate.py gate-review` with the window and `--title TEXT` for the file name (`where.py gate-review --title TEXT` gives the path). Fill Achievements and gaps from Stage results and Milestones, one to three Options and a Recommendation: only a proposal of Go, Conditional Go or Hold, with the reasons and conditions; a condition or trigger uses only dates and facts from the registers or from the user.
2. **Exception report.** Ask which tolerance is forecast to be breached and by how much; write `not recorded` for what the user does not give. Run `generate.py exception-report --title TEXT`. Fill Cause, Options and Recommendation from the user and the tables.
3. **Acceptance certificate.** Run `generate.py acceptance-certificate`. Fill Conditions and exceptions only as the user states them. A goal without `accepted_on` stays `not accepted`; record an acceptance in `goals` first (`references/track.md`), never in the document.
4. Leave Decision and Sign-off empty (`SKILL.md`, Working rules: never sign for a person). Put every `note:` line from `generate.py` and every gap into Open questions. Run `structure_check.py`. If the document exists, follow `references/draft.md` step 6.

## Definition of done

Defined once in `SKILL.md` (Definition of done).

## Sign-off and acceptance

A goal's acceptance criteria are in `goals` (`acceptance`, `accepted_by`, `accepted_on`; `SKILL.md`, Working rules). Fill the last two only with the name and date the user gives. A goal is `done` when its acceptance is signed off.

## Meeting agenda

1. Ask for the meeting date if it is not given; ask nothing else first.
2. Draft `meeting-agenda` (`references/draft.md`): `generate.py meeting-agenda --as-of <meeting date>` pre-fills `Decisions needed`, `Open actions`, `Overdue tasks and milestones` and `High risks` with `Minutes` set to `not set`; fill `{{title}}`, `Purpose`, `Attendees` and any user-given minutes. Change no register.
3. Give minutes per item only from the meeting length or the times the user states; otherwise write "not set".

## Meeting minutes

1. Take the notes or transcript the user gives. Extract decisions, actions (owner and due) and open questions. Mark a missing owner or date and ask; never guess.
2. Register them: a `MTG-` entry, the `DEC-` entries and the `ACT-` entries (`references/track.md`). Link the minutes in `minutes_doc` once drafted.
3. Draft `meeting-minutes` (`references/draft.md`): `generate.py meeting-minutes --entry <MTG-id> --as-of <meeting date>` pre-fills the meeting header, `Decisions` and `Actions` (default file name `<date> - Meeting minutes <MTG-id>.md`; pass `--title "Meeting minutes <MTG-id>"` with `where.py` and at Finish); fill `Absent`, `Purpose`, `Discussion summary` and `Next meeting`. Every decision and action carries its id.

## Sprint review

1. Draft `sprint-review` (`references/draft.md`): `generate.py sprint-review <period>` (add `--week` for a weekly sprint) pre-fills `## Summary`, `## Goal progress`, `## Completed tasks`, `## Carried over` and `## Open issues and changes` from `tasks`, `goals`, `issues`, `changes` and `roster`. If the document already exists, follow `references/draft.md` step 6.
2. Fill `## Increment demoed`, `## Stakeholder feedback` and `## Backlog updates` from the registers and what the user states (never invent feedback or demoed work; committed scope, priority, owner or date changes need a change request). Put any `note:` lines from `generate.py` into `## Open questions`.

## Retrospective

1. Start from facts. Offer to draft `delivery-report` first.
2. Ask what went well, what did not and what was learned, unless the user has given it. Write it blameless.
3. Add each improvement as an `ACT-` entry with an owner and a due date, then draft `retrospective` (`generate.py retrospective <period>` or `--from YYYY-MM-DD --to YYYY-MM-DD` pre-fills `Facts`; fill `What went well`, `What did not go well`, `What we learned`, `Improvements` (one row per `ACT-` entry you just added; the register cannot tell improvements from other open actions) and `Carry forward to the next plan`).

## Project closure

Trigger: the user says the project is ending or asks for the end report.

1. List what is still open with `docs_audit.py --closing` (read-only; open tasks, actions, changes and decisions, goals without `accepted_on`, open risks and issues with no `handed_to`, drafts, stale documents). Show the counts and ask, per group, whether each item is done, dropped or deferred. Never change an entry unasked (`references/track.md`).
2. Ask for what the registers do not hold, one group at a time: final dates for the milestones, final spend per budget item with no `actual`, contract and vendor close-out, who takes over each residual risk or issue (after a yes, write it to the entry's `handed_to` as a role or team; `references/track.md`), which people are released, which environments are retired or kept and which `schedule` entries in `pmo/config.yaml` are stopped or paused (one row each in `## Team and environments`). Anything not given is written as `not recorded`.
3. Draft `project-closure` (`references/draft.md`): `generate.py project-closure` pre-fills `Objectives and goals`, `Schedule`, `Budget`, `Changes`, `Dropped or deferred`, `Residual risks and issues` and `Team and environments` from the registers; fill `Summary`, `Contract and vendor close-out` and any user-given final dates, spend, disposition reasons or release/retirement dates. A goal is met only when `accepted_on` is set. Compute a variance only from two given figures.
4. Leave Sign-off blank (`SKILL.md`, Working rules: never sign for a person). Offer a `retrospective` or `lessons-learned` next.

## Handover plan

Trigger: the project is nearing its end and the user asks for the handover or transition to operations. Pairs with `project-closure`.

1. Pre-fill what the registers hold: one custody row per accepted goal and finished deliverable task (Accepted is `no` until the user says operations accepted it), one environment row per `environments` entry (current owner role from its `owner`), support roles from `roster` and `teams`. Anything else is `not recorded`.
2. Ask, one group at a time, for what the registers do not hold: the custodian team per deliverable, runbooks and training, the support model and escalation roles, the hypercare dates and exit criteria, who owns each environment next.
3. Draft `handover-plan` (`references/draft.md`): `generate.py handover-plan` pre-fills `Deliverables custody` and `Environment and access ownership`; fill `Summary`, custodian teams, locations, runbooks, training, support model, hypercare and new owner roles. Names and roles only. A credential the user offers is refused and never written (`SKILL.md`, Working rules: No credentials).
4. Leave Operations acceptance sign-off blank (`SKILL.md`, Working rules: never sign for a person).

## Lessons learned

Trigger: the project is ending or the user asks for the lessons learned document. Pairs with `project-closure`.

1. Check the lessons register. If it does not exist or has no entries, say so, offer to capture lessons first (`references/track.md`) and stop; draft only if the user still asks (the document then says no lessons are recorded). Never invent lessons.
2. Draft `lessons-learned` (`references/draft.md`): `generate.py lessons-learned` pre-fills the counts, `## Lessons by category` (grouped in `vocab.lesson_category` order) and `## Follow-ups still open` (non-closed lessons). If `Lessons learned.md` already exists, follow `references/draft.md` step 6 (`--stdout`, show differences, replace only generated sections after a yes).
3. Fill the synthesis sections (`## What went well`, `## What to change next time`, `## Patterns that repeated`) for someone who was not on the project, citing lesson ids from the register and, when present, reading existing `retrospective` documents, `issues` and `changes`. Put any `note:` lines from `generate.py` into `## Open questions`.

## Benefits review

Trigger: the project closed 3, 6 or 12 months ago and the user asks whether the promised value arrived. Follows `project-closure`.

1. Check the `benefits` register. With no entries, say so, offer to capture benefits first (`references/track.md`) and stop. Never invent benefits.
2. Ask for the actual value of each benefit or dis-benefit that has none, one at a time; a value the user does not give stays empty and reads `pending`, never zero. Write given actuals to the register only after a yes (`references/track.md`).
3. Draft `benefits-review` (`references/draft.md`): `generate.py benefits-review` pre-fills the counts, `## Benefit table` and `## Dis-benefits` (dis-benefits stay apart, with status worded for a harm: `planned` as `expected`, `realised` as `occurred`, `missed` as `avoided`). If `Benefits review.md` already exists, follow `references/draft.md` step 6.
4. Fill Summary, Adoption and Variances and reasons only from the tables and what the user says (never report an occurred dis-benefit as success). Add a Follow-up actions row for each lagging benefit or occurred dis-benefit, owner from the user. Leave Sign-off blank (`SKILL.md`, Working rules: never sign for a person).

## Promote a pre-project

Trigger: `project.stage` is `pre-project` and the user says the Go decision was made, or asks to promote or approve the project. A No-Go is only logged (step 1).

Confirm each step on its own; write nothing before that step's yes.

1. **Log the Gate 0 decision** as a `DEC-` entry: who decided, the date and the reason, only as the user gives them. Ask for a missing one; never guess.
2. **Set the stage.** In `pmo/config.yaml` set `project.stage: active`. Ask for the project manager if the config has none.
3. **Seed the charter.** Draft `project-charter` (`references/draft.md`) from the approved business case and the `objectives`; with no finished or approved business case, say so and use only the `objectives`. Leave anything neither holds empty and list it under Open questions. Leave sign-off blank. Offer to add the business case's expected benefits to the `benefits` register (`references/track.md`).

## Project kickoff

Trigger: the user asks to prepare for kickoff or check whether the project is ready to start.

Read `project-charter` (if present under `paths.documents`), `roster`, `risks`, `assumptions`, the house rules (`paths.house_rules`, if present) and `pmo/config.yaml` (`schedule`, `project.manager`). Tick `[x]` only when the files show it; never invent a tick (`SKILL.md`, Safety rule 2).

1. **Show the readiness checklist:**
   - Charter signed off (`project-charter` exists, `status: finished` and `## Approval` has a signer)
   - Roster confirmed (`roster` has at least one entry and none is `origin: proposed`)
   - Initial risks and assumptions logged (both `risks` and `assumptions` have at least one entry)
   - Reporting rhythm agreed (`schedule` in `pmo/config.yaml` has an entry, or a finished charter states reporting under `## Governance`)
   - Definition of done agreed (the house rules or a finished charter state it beyond starter placeholders)
2. **List what is missing and offer starter minutes.** List every unticked item as an open gap for the meeting. Offer to record the kickoff `MTG-` entry and draft a starter `meeting-minutes` document (`## Meeting minutes`) once the user gives the meeting date and confirms. Write nothing before a yes (`SKILL.md`, Safety rule 3).

## RACI matrix

Trigger: the user asks for a RACI matrix.

1. **Check the `raci` register.** If the register file does not exist or has no entries, read `goals`, `milestones`, `roster` and `stakeholders` (when present), propose a RACI table (every row has at least one `R` and exactly one `A`), show it and wait for a yes before creating `raci` and writing entries (`references/track.md`).
2. **Draft `raci-matrix`** (`references/draft.md`): `generate.py raci-matrix` pre-fills `## Matrix` and `## Notes`. If `RACI matrix.md` already exists, follow `references/draft.md` step 6.
3. **Check and reply.** Run `structure_check.py` (verifies valid `R`, `A`, `C`, `I` cells, one `A` and at least one `R` per row) and copy any `note:` lines into `## Open questions`.

## Decision log

Every decision is a `DEC-` entry with title, context, decision, `decided_by`, `date` and status. Add `options` and `consequences` when others must understand the decision later. Link a replaced decision with `supersedes`. The `decision-log` document is generated (`generate.py decision-log` pre-fills the table from the `decisions` register): after any decision change it is stale, so offer to redraft it (never unasked).


## Do not

- Break a rule in `SKILL.md`: Working rules "Never sign for a person", "Existing documents are hand-edited", "Do not regenerate unasked".
