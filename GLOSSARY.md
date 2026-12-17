# pmo-docs

A project office kept in plain files: an agent tracks a project's facts and drafts its documents from them. One word per concept; the words under _Avoid_ mean the same thing and are not used.

## Where things live

**Skill**:
The shared part: rules, playbooks, default templates and scripts, the same for every project.
_Avoid_: engine, plugin (the plugin is only a way of installing the skill)

**Project**:
A user's repository that uses the skill and keeps its own settings, registers and documents.
_Avoid_: workspace, instance, client

**Override**:
A project's own copy of a template that replaces the skill's default as a whole.
_Avoid_: customisation, patch, fork

**Playbook override**:
A project's copy of a playbook in `pmo/playbooks/` that replaces the skill's default.
_Avoid_: custom playbook, local playbook

**Drift**:
The state of a template or playbook override when the skill's default has moved to a newer version.
_Avoid_: divergence, desync

**House rules**:
The project's own rules, added to the skill's rules.
_Avoid_: project rules, conventions, local rules

**Stack**:
The technology or framework the project code is built on (for example Next.js, Express, Django).
_Avoid_: technology, tech stack, platform

**Stack file**:
A one-page reference file (`references/stacks/<stack>.md` or `pmo/playbooks/stacks/<stack>.md`) with standard headings explaining where routes, models, permissions, config and tests live in a stack.
_Avoid_: tech guide, cheat sheet, framework guide

**Skill version**:
The version of the skill (`metadata.version` in `SKILL.md`) that last brought a project's `pmo/` up to date, recorded as `skill_version` in `pmo/config.yaml`. A project with a missing or older one is behind.
_Avoid_: project version, install version

**Launcher**:
The project script (`pmo/bin/pmo`) that finds the installed skill and runs one of its scripts with the project root set.
_Avoid_: wrapper, runner, CLI, entrypoint

**pmo/.me**:
A local, untracked file holding the roster slug of the person working.
_Avoid_: user config, identity file

## People

**Project manager**:
The person who runs the project and is named on its documents.
_Avoid_: owner, lead, sponsor

**Owner**:
The person responsible for one entry, named by their roster slug.
_Avoid_: assignee, responsible

**Roster**:
The register of the project's people: one entry per person with a slug, name and role.
_Avoid_: members, people list, team (a team is a work stream)

**Editor**:
The roster slug named on a draft document, identifying who is currently editing it.
_Avoid_: author, writer, assignee

## Facts

**Register**:
A file holding every entry of one kind (tasks, risks, issues, decisions, ...). Registers are the only source of facts.
_Avoid_: tracker, log, list, database

**Goal**:
An optional entry of the `goals` register: an output with acceptance criteria. A task may name its goal in the `goal` field. Not the same as a task's priority, which is a level (high, medium, low) from the vocabulary.
_Avoid_: priority (for a goal)

**Blocked task**:
An open task whose status is in `registers.tasks.blocked`. The RAG rule and the status-report Blockers table count only these. `overdue.py`, `health.py` and `query.py --blocked` also count a task as blocked while an entry it names in `depends_on` (task ids) or `dependency` (`dependencies` ids) is still open. A cycle in `depends_on` is a register error.
_Avoid_: stuck, waiting (for the state)

**Entry**:
One unit in a register, with its own id (for example T-014).
_Avoid_: row, record, item, line

**Id width**:
The minimum number of digits in an id's number, `project.id_width` (default 3, so `T-004`; 0 means not padded). A longer number such as `T-1000` is valid. `renumber.py --pad` rewrites older, shorter ids.
_Avoid_: id length, padding (for the setting)

**Origin**:
An optional field on every entry that says where it came from: `stated` (the user said it) or `proposed` (the agent inferred it and the user has not confirmed it).
_Avoid_: source, provenance

**Vocabulary**:
The allowed values for an entry's fields, such as statuses, priority levels and severities.
_Avoid_: enum, allowed values, lookup

**Validation**:
A rule every entry must meet, set by the vocabulary and the register's fields.
_Avoid_: check, lint

**Definition of done**:
The rule for when a task may be marked `done` (the user confirms it was tested, or agrees to mark `no test evidence recorded` in `notes`); house rules cannot remove it.
_Avoid_: DoD, exit criteria, done rule

**Renumber**:
Fixing duplicate ids after a merge with `renumber.py` (`renumber.py --pad` instead pads short ids to the id width): the first copy (or keeper) keeps the id, later copies get the next free numbers and move to the end of the list, and confirmed references are rewritten.
_Avoid_: re-id, reassign, relabel

**View**:
A read-only summary rendered from registers, never edited by hand.
_Avoid_: report, dashboard

**Export**:
A CSV or XLSX file `export.py` writes from the registers under `paths.exports`. It is a generated view: edits made in a spreadsheet return only through intake, with confirmation, never by overwriting a register.
_Avoid_: backup, sync, round-trip

**Risk rating**:
The view-only `rating` column of the risks view (`Critical`, `High`, `Medium`, `Low`, or `not set`), computed from `probability` and `impact` positions in `vocab.risk_level`: score `(pos(probability) + 1) * (pos(impact) + 1)` over `n * n` (`1` is `Critical`, `0.5` or more is `High`, `0.3` or more is `Medium`, else `Low`).
_Avoid_: severity (severity is for issues), risk score (the numeric product used only to sort)

**Catalogue**:
The generated view (`pmo/views/catalogue.md`) listing every doc type, its family, when to make it, and its publish settings.
_Avoid_: document index, doc list

**Family**:
The group a doc type belongs to in the catalogue (`doc_types.<type>.family`): one of the five PMI process groups (Initiating, Planning, Executing, Monitoring and Controlling, Closing) or Product for product documentation; the allowed values are `vocab.doc_family`. The names follow PMI; the mapping of each type is the skill's own, not PMI's.
_Avoid_: category, group, class

**Project stage**:
Where the project is in its life (`project.stage`): pre-project, active (default), closing or closed.
_Avoid_: phase, project status

**Guided discovery**:
Asking analyst questions from a brief and proposing register entries; nothing is written before a yes.
_Avoid_: intake (that is for chat exports), interview

**Discovery notes**:
A one-page document of early thinking about an idea, before requirements exist; unknowns stay listed as unknowns.
_Avoid_: opportunity assessment, requirements draft

**Project proposal**:
A short pitch asking whether to invest in a feasibility study or business case; its size figures are estimates.
_Avoid_: project brief, business case

**Feasibility study**:
A comparison of at least two approaches across technical, operational, financial, legal and compliance, and schedule feasibility.
_Avoid_: business case, options paper

**Business case**:
The investment justification: options (always including doing nothing), costs, benefits and the Gate 0 decision.
_Avoid_: proposal, funding request

**Gate 0**:
The Go / No-Go decision on whether an idea becomes a project.
_Avoid_: kickoff approval, stage gate

**Benefits review**:
The check, 3, 6 or 12 months after closing, of baseline against target against actual for each benefit, with dis-benefits shown apart so an occurred harm is never reported as success. An entry with no actual value is pending, not zero.
_Avoid_: post-implementation review, value report

**Handed to**:
The role or team that takes over an open risk or issue when the project closes (`handed_to`). `docs_audit.py --closing` lists open ones without it.
_Avoid_: transfer note, owner after close

**Handover plan**:
The record of what passes to operations: who keeps each deliverable and whether they accepted it, runbooks, support, hypercare and environment ownership.
_Avoid_: transition plan, BAU plan

**Hypercare**:
The window after go-live in which the project team still gives extra support, ending at agreed exit criteria.
_Avoid_: warranty period, stabilisation

**Week start**:
The day a project's working week begins (`project.week_start`, default Monday).
_Avoid_: start of week, calendar start

**Requirement**:
An entry of the `requirements` register (`REQ-`): a functional or technical condition the product must meet.
_Avoid_: spec, feature request, demand

**Test**:
An entry of the `tests` register (`TST-`): a test case or verification step linked to tasks or requirements, with optional `scenario` and `priority`. Not the same as a check on a document.
_Avoid_: check, test spec

**Environment**:
An entry of the `environments` register (`ENV-`): a runtime context (e.g. dev, staging, prod) where the product runs.
_Avoid_: stage (for an environment), tier, deployment

**Quality plan**:
The `quality-plan` document: quality standards, review gates, test levels, environments, each goal's acceptance criterion and acceptor, requirements with their linked tests (those with none are flagged) and the definition of done.
_Avoid_: test plan, QA plan

**Permission**:
An entry of the `permissions` register (`PERM-`): an access rule mapping a role or action to an entity or operation; its `roles` map each role to a condition.
_Avoid_: right, privilege, auth rule, ACL

**Fact**:
An entry of the `facts` register (`FACT-`): one key/value row that fits no other register, such as a test-data prerequisite.
_Avoid_: setting, note, parameter

**Benefit**:
An entry of the `benefits` register (`BEN-`): a value the project promised (`effect` empty or `benefit`), with its `kind`, measure, target and review date.
_Avoid_: outcome, value item

**Dis-benefit**:
An entry of the `benefits` register (`BEN-`) with `effect: disbenefit`: a measurable harm or negative consequence expected from the project. Kept apart from positive benefits in `benefits-review`, where its `status` is worded for a harm (`planned` as `expected`, `realised` as `occurred`, `missed` as `avoided`).
_Avoid_: negative benefit, side effect, drawback

**Lesson**:
An entry of the `lessons` register (`LL-`): one lesson learned, with its root cause and a recommendation for later work. A retrospective is a document about one period; a lesson is kept for the whole project and synthesized in a `lessons-learned` document at closing.
_Avoid_: learning, takeaway, insight

**Stakeholder**:
An entry of the optional `stakeholders` register (`STK-`): a person or group outside the delivery team with their influence, interest, expectations, channel and cadence. Kept separate from the roster, with roles or channel names rather than real contact details.
_Avoid_: contact, external member

**Budget row**:
An entry of the `budget` register (`B-`): one cost line. `low`, `medium` and `high` are estimates; `approved` is the agreed amount, `actual` what was spent and `committed` what is contracted but not yet spent. `rate` is the project currency units per 1 unit of the row's `currency`, fixed when the row was booked.
_Avoid_: cost item

**Budget report**:
The `budget-report` document: budget lines in the project currency with baseline, approved, actual, committed, forecast and variance, sums by category and period, the lines over budget and a RAG of the forecast total against the approved total. Cancelled rows are left out.
_Avoid_: cost report

**Forecast**:
On a budget row, `actual` plus `committed`, using only the values present; empty when both are missing, never 0.
_Avoid_: projection, estimate (the `low`, `medium` and `high` fields are estimates)

**Question**:
An entry of the optional `questions` register (`Q-`): one thing the client has to answer, with its status (open, sent, answered, dropped), the dates, the answer in short and the entries it changed. Not the `## Open questions` section of a document, which lists gaps in that document.
_Avoid_: query, clarification

**Variance**:
On a budget row, forecast minus `approved`, only when both are known; positive means over budget.
_Avoid_: delta, overrun

**Vendor**:
An entry of the optional `vendors` register (`VND-`): one supplier contract, with the item supplied, a contract reference, start, end and renewal dates, value and currency. Holds contract references only, never contract copies or credentials. `overdue.py` lists open vendors whose renewal or end is past or near.
_Avoid_: supplier, contractor

**RACI**:
An entry of the optional `raci` register (`RACI-`): one deliverable and who is Responsible (`R`), Accountable (`A`, exactly one), Consulted (`C`) and Informed (`I`), using roster slugs or role names.
_Avoid_: responsibility row, ownership entry

**Team**:
A work stream in the `teams` register; not a group of people.
_Avoid_: squad, department, division

**WBS**:
Work breakdown structure number: an optional dot-separated code (such as `"1.2.1"`) on a task or goal entry that places it in the deliverable hierarchy. Once assigned, a WBS number is never renumbered. A goal and a task never share one.
_Avoid_: outline number, hierarchy id

**WBS tree**:
The nested list in the `scope-wbs` document: goals, under each goal its tasks, under each task its subtasks. An entry's `wbs` is its number; one without a `wbs` is numbered by its position among its siblings. Tasks with no goal sit under a last branch "No goal".
_Avoid_: outline, hierarchy

**WBS dictionary**:
The table in the `scope-wbs` document with one row per goal in the WBS tree: its WBS number, deliverable, description, acceptance criterion and owner.
_Avoid_: glossary, deliverable list

**Parent**:
An optional `parent` field on a task or goal entry: the id of another entry of the same register that this one is part of. Views list the child under its parent, marked `↳`.
_Avoid_: subtask (for the field), epic

## Documents

**Doc type**:
A kind of document the project produces, such as a project charter or a weekly status report.
_Avoid_: document kind, template type

**Timeline**:
The generated view (`pmo/views/timeline.md`): a Mermaid gantt of tasks (bars), milestones and goals (points on `due`), with entries that have no `due` listed below the chart.
_Avoid_: schedule, gantt view

**Template**:
The skeleton and contract of one doc type: the sections a document must have and the checks it must pass. The checks are declared in the template's own front matter, so an override carries its own.
_Avoid_: form, skeleton, boilerplate

**Check**:
A rule a draft must meet, declared in the front matter of its doc type's template. A check that names a missing section fails, or only warns on a document made from an older template version.
_Avoid_: lint, test

**Open questions**:
The section of a document (`## Open questions`) that lists every value that is missing or unconfirmed, such as `not set` or `not provided`.
_Avoid_: TODOs, gaps, unknowns

**RAG**:
Red, amber or green: a status rating in a report. The document states the rule used.
_Avoid_: traffic light, health

**Period**:
The span of time a document covers, such as a week or a month.
_Avoid_: cycle, sprint, interval

**Window**:
The first and last day a dated document covers, from its period (`where.py`).
_Avoid_: date range, span, timeframe

**Document**:
One doc type written for one period (or once, where the doc type has no periods). It is a draft until it is finished.
_Avoid_: doc, output, deliverable

**Technical document**:
A document drafted from the code or technical registers, such as an API reference, integration guide, architecture overview, user guide or entity lifecycle.
_Avoid_: engineering doc, code doc, system doc

**Draft**:
A document that is not finished yet.
_Avoid_: working copy, WIP

**Stakeholder plan**:
The `stakeholder-plan` document: power/interest summary, engagement approach, communication matrix and escalation path, generated from the `stakeholders` register. Distinct from `stakeholder-update`, which is one periodic message to stakeholders.
_Avoid_: communications plan, comms matrix

**RACI matrix**:
The `raci-matrix` document: deliverables as rows against roster people or roles as columns (`R`, `A`, `C`, `I`), generated from the `raci` register and checked for at least one `R` and exactly one `A` per row.
_Avoid_: responsibility matrix, ownership grid

**Generator**:
A script (`generate.py`) that pre-fills a document's register-derived sections before agent editing.
_Avoid_: auto-generator, builder, scaffolder

**Finish**:
The step that marks a draft finished: version recorded, comments removed, checks passed.
_Avoid_: finalise, finalize, close, complete

**Command**:
A slash command the user types to start a fixed task, `/pmo-docs:init` or `/pmo-docs:publish`. The agent never starts one on its own.
_Avoid_: recipe, skill, macro

**Publish**:
The process of copying finished documents to the configured folder or repository with `publish.py`: the user types `/pmo-docs:publish`, or the agent shows the dry-run listing and copies after the user says yes.
_Avoid_: deploy, push, export, sync

**Publish target**:
Where `publish.py` (or `/pmo-docs:publish`) copies finished documents, set by `publish.mode` and `publish.path` in the config: `folder` (a folder inside the project) or `repo` (the top level of another local git repository, where a commit is made only after the user says yes and nothing is pushed).
_Avoid_: destination, remote, export folder

**Publish conflict**:
The state `publish.py` reports when a file already exists at the publish target with different content. It is overwritten only with the user's yes for that file. A finished document that fails the structure check is reported as invalid and is never copied.
_Avoid_: collision, diff

**Published copy**:
The copy of a finished document written to the publish target.
_Avoid_: export, artifact, published file

**Stale**:
Said of a finished document when a register it was made from or a setting in its `quoted_settings` has changed since it was finished. A view is stale when its register changed and the views were not rendered again (`render_views.py --check` prints `stale view`).
_Avoid_: outdated, out of date

**Overdue risk or issue**:
An open risk or issue raised more than `project.overdue_after_days` days ago. Risks and issues have no due date, so this setting is their limit; for tasks and actions, overdue means the due date has passed. `overdue.py` lists them; nothing is changed.
_Avoid_: stale (that word is for finished documents and views)

**Query**:
The read-only filter `query.py` runs over one register or all: by owner, status, open or closed, period, overdue, blocked (tasks only), tag, sub-project, priority or goal. It prints a table or ids and writes nothing.

**Health summary**:
The one-screen output of `health.py`: RAG with its reason, open, overdue and blocked counts, entries per register and stale documents. It reads the registers and documents and writes nothing.

**Portfolio**:
A read-only roll-up table (`portfolio.py --projects DIR ...`) across several project folders, showing each project's name, stage, RAG, overdue tasks, open High/Critical risks, next open milestone and stale documents.
_Avoid_: program view, multi-project dashboard

**Meeting agenda**:
The `meeting-agenda` document: the items a coming meeting must handle, taken from the registers, each with its time. Minutes (`meeting-minutes`) record what happened.
_Avoid_: meeting plan

**Management plan**:
One of the ten Planning-family plans (`risk-`, `scope-`, `requirements-`, `schedule-`, `cost-`, `resource-`, `communications-`, `procurement-`, `change-`, `configuration-management-plan`) that follow PMI names and define how that area is run. They share one section layout, link to related delivery or governance documents instead of repeating their tables, and may quote config settings tracked through `quoted_settings`.
_Avoid_: subsidiary plan, knowledge area plan

**Benefits management plan**:
The `benefits-management-plan` document (Initiating family), drafted after the business case is approved and before delivery starts: strategic alignment, promised benefits, measurement and review schedule, dis-benefits, risks to the benefits and ownership after handover.
_Avoid_: value realisation plan, benefits plan

**Statement of work**:
The `statement-of-work` document: purpose, scope in and out, deliverables with acceptance and approver, schedule, payment, standards and roles for work scoped to an external vendor. It is not a legal contract; it may show `vendors.contract_ref` and links to budget lines through `budget.vendor`.
_Avoid_: SOW, contract, vendor agreement

**Product description**:
The `product-description` document (follows PRINCE2 names), one per deliverable (`goals` entry): purpose, parts, format, quality criteria, tolerance, check method and producer/reviewer/approver responsibilities.
_Avoid_: deliverable spec, product spec

**Development approach**:
The `development-approach` document: whether delivery is predictive, adaptive or hybrid and why, the phases and milestone exit criteria that end each, delivery rhythm and per-deliverable differences.
_Avoid_: delivery methodology, SDLC doc

**Snapshot**:
The file `snapshot.py` writes under `paths.snapshots` at Finish: register hashes, the ids and statuses of tasks, risks, issues and actions, and git commit ids where there are git repositories.

**Trend**:
The `## Trend` section of the `status-report`: one row per snapshot dated in the period (a weekly report looks back four weeks, a monthly one uses its month) with the count of tasks, risks, issues and actions per status, read from the snapshots when the report is generated. With fewer than two snapshots it holds one `None` row.
_Avoid_: history, burn-down

**Stage plan**:
The `stage-plan` document (follows PRINCE2 names) for one time-bounded delivery stage (defined by dates or an end milestone, distinct from `project.stage`): `generate.py` pre-fills stage dates, deliverables, milestones, open tasks, team capacity, budget lines and linked tests, and the agent drafts stage goal, tolerances, quality checks and risks.
_Avoid_: phase plan, sprint plan

**Gate review**:
The `gate-review` document (follows PRINCE2 names) that closes one delivery stage (same window as a stage plan) and is also the end-stage report, through its "Stage results" section: `generate.py` fills stage results, milestones, open risks and open issues, and the agent proposes options and a Go, Conditional Go or Hold recommendation; the decision, names, dates and signatures stay empty for people.
_Avoid_: end-stage report (a separate type), phase gate

**Capacity plan**:
The `capacity-plan` document: `generate.py` computes per person the available days (working days minus leave), open tasks, summed `estimate_days` of open tasks and load (estimated days divided by available days), with an `unassigned` row; anything missing reads `not provided`. The agent writes flags, recommendations and open questions.
_Avoid_: resource plan (a separate type)

**Exception report**:
The `exception-report` document (follows PRINCE2 names) that raises a forecast breach of a tolerance: `generate.py` fills the current position (open tasks, overdue tasks, open risks, issues and changes, budget approved against forecast), and the agent writes cause, options and a recommendation; the decision stays empty for people.
_Avoid_: escalation, incident report

**Acceptance certificate**:
The `acceptance-certificate` document listing every goal with its output, acceptance criteria, acceptor and `accepted_on` date from the `goals` register (`not accepted` when no date is set); signatures stay empty for people.
_Avoid_: sign-off sheet, completion certificate

**Go-live plan**:
The `go-live-plan` document (Executing family) for a release or production cutover: `generate.py` pre-fills environments, milestones, open and blocking tasks, and smoke and acceptance tests from the registers, and the agent completes the freeze window, go/no-go readiness checklist, cutover sequence, rollback criteria and trigger, and launch communications.
_Avoid_: cutover plan, launch plan, release checklist

**Sprint review**:
The `sprint-review` document (Executing family) for one period: `generate.py` pre-fills the period's completed and carried-over tasks, goal progress, and open issues and changes from the registers, and the agent completes the increment demoed, stakeholder feedback and backlog updates.
_Avoid_: demo notes, iteration review

## Languages

**Language**:
A language documents are written in (the draft language, `languages.draft`) or translated into (a translation language).
_Avoid_: locale

**Original**:
The document a translation is made from.
_Avoid_: master, source document

**Translation**:
A document in another language, next to its original as `<name>.<lang>.md`, with the same headings, tables, ids, numbers, list items and ticked boxes.
_Avoid_: localisation, version

**Parity**:
The state of a translation that has the same headings, tables, ids, numbers, list items and ticked boxes as its original (`parity_check.py`).
_Avoid_: match, sync

**Stopword list**:
The common words of one language (`assets/i18n/stopwords/<code>.txt`) that the term extractor never starts or ends a term with.

**Translation glossary**:
The term list of one language: one file with an Approved and a Proposed section. The agent uses the Approved rows and only appends to Proposed.
_Avoid_: dictionary, term base

**Names file**:
The optional YAML file of one language with the wording of register text (roster names, task titles): `approved:` and `proposed:`, each register to id to field to text. Same rules as the translation glossary.
_Avoid_: name map, side map

**Strings file**:
The YAML file (`assets/i18n/<code>.yaml`, optionally overridden key by key by `languages.<code>.strings`) that holds a language's `meta:` defaults, `strings:` translations of headings, columns, labels and empty words, and optional `enums:` display values.
_Avoid_: locale file, i18n bundle, message catalog

**Localized template**:
A default template whose headings, table column headers, label lines and `checks:` section and column names have been mapped through a language's strings file (`localize_template`, printed by `where.py --template`), keeping HTML comments as written.
_Avoid_: translated template, i18n template

**Sub-project**:
A part of a project with its own stack or docs folder (api, web, mobile), listed under `subprojects` in the config. A register tags its entries with an optional `subproject` field whose values must be listed ids. A doc type with `per_subproject: true` has one document per sub-project.
_Avoid_: module, component

**Behind**:
Said of a draft whose registers or quoted settings changed since it was made, or of a translation whose original changed after it was translated. `docs_audit.py` lists a behind draft under its Stale heading, as "draft is behind: register `<register>` changed since the draft was made" (or "setting `<setting>` changed since the draft was made"), and a behind translation under Translation behind.
_Avoid_: stale (that word is for finished documents and views), outdated

## Agent work

**Intake**:
Reading a chat export or a spreadsheet (.csv, .tsv, .xlsx) and proposing register entries from it; nothing is written before the user confirms.
_Avoid_: import, ingest

**Made by**:
The catalogue column that says whether a document type is filled by a script (`generator`) or by the agent (`agent`).
_Avoid_: author, source

**Playbook**:
Step-by-step instructions the agent follows for one kind of request. The skill keeps them in `references/` only because the Agent Skills spec names that folder.
_Avoid_: reference, guide, procedure, mode

**Recipe**:
A named request with fixed inputs (such as weekly-status) that has its own playbook and produces a draft (`team-review` produces a checklist and writes nothing unless asked). It may edit registers, but never publishes or sends.
_Avoid_: workflow, command, routine, macro

**Schedule**:
An optional list of recipes and run times in the project config (`schedule`) that records what runs unattended.
_Avoid_: cron job, scheduled task, automated run, timer

**Project kickoff**:
The readiness check against registers, config and charter (`references/govern.md`) and starter `meeting-minutes` before delivery starts.
_Avoid_: onboarding, launch meeting
