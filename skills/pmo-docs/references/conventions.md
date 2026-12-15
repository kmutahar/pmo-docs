---
playbook_version: 1
---

Reads: pmo/config.yaml (paths, registers, doc_types).

# Conventions

Formats and tools shared by the playbooks. Behaviour rules are in `SKILL.md`; this file holds only formats and facts.

## Folders

All paths come from the config (`paths`), relative to the project root. Defaults:

| Key | Default | Holds |
|---|---|---|
| `registers` | `pmo/registers` | one YAML file per register |
| `views` | `pmo/views` | generated Markdown views, committed, never edited by hand |
| `templates` | `pmo/templates` | the project's own templates (overrides) |
| `playbooks` | `pmo/playbooks` | the project's own playbooks (overrides) |
| `documents` | `pmo/documents` | drafts and finished documents |
| `house_rules` | `pmo/house-rules.md` | the project's own rules |
| `snapshots` | `pmo/snapshots` | one JSON file per Finish run (`<YYYY-MM-DD>.json`): each register's hash, and the id and status of every task, risk, issue and action (no text); written by `snapshot.py` |

Templates and playbooks follow the lookup rule: the project's file in `paths.templates` or `paths.playbooks` wins over the skill's default. Playbook lookup includes subfolders such as `stacks/`: `<paths.playbooks>/stacks/<stack>.md` overrides `references/stacks/<stack>.md`.

A config the skill refuses (every script then exits 2 with one line on stderr per problem; type errors, paths that leave the project and the other config checks are listed together): not valid YAML or not UTF-8 text, a value of the wrong type, a missing `paths` key, a path or a `doc_types.<type>.name` or `title` that leaves the project (a `/` or a backslash in `name` or `title`), or no `pmo/config.yaml` in the project.

The project launcher `pmo/bin/pmo` (mode 755) is written at setup. It is checked into git and runs skill scripts without knowing where the skill is installed.

## Where a document lives

Run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py <type> [period] [--week] [--as-of YYYY-MM-DD] [--hashes] [--title TEXT] [--lang CODE] [--subproject ID]`. It prints `key: value` lines: the document path and whether it exists, the template path and whether it is the skill's or the project's, `template_version`, `based_on`, `drift`, `generated_from`, `stale_days`, `window` (`YYYY-MM-DD..YYYY-MM-DD`), `translations` (the codes the type translates into, or `none`), `translate` (`in-period` or `after-close`) and, with `--hashes`, `source_hashes`. With `--lang CODE`, `document` is the translation's path and these lines follow it: `original`, `original_exists`, `translation_of` (the value for the front matter, quoted), `lang`, `dir`, `glossary`, `names` (`none` when not configured); `--hashes` then prints `source_hash` (the hash of the original's body, or `none`) instead of `source_hashes`. A code the type does not translate into exits 2. When the config has `subprojects`, one `subproject: <id> kind=<kind> stack=<stack> docs_dir=<docs_dir>` line follows per sub-project (unset parts left out). For a `per_subproject` type, `--subproject ID` (required, one of the `subprojects` ids) fills `{subproject}` in the path and adds one `entries_<register>: <ids>` line per `generated_from` register that has a `subproject` field, listing the entries tagged with that id.

`where.py --delta [--as-of DATE]` (no type) compares the tasks, risks, issues and actions with the latest snapshot dated before the as-of date (default today). It prints `delta: since <date>`, then `changed_<register>: <ID> <old>-><new>`, `added_<register>: <ID> <status>` and `removed_<register>: <ID> <status>` lines (comma-separated ids; a register with no difference has no line), or `delta: no snapshot` when there is none.

The file name comes from the doc type's `name` in the config. Tokens: `{title}` is the type's `title` (or overridden by `--title`); `{subproject}` is the id given with `--subproject` (only for a type with `per_subproject: true`); `{period}` is the month `YYYY-MM` (or the week `YYYY-Www` with `--week`, starting on `project.week_start`); `{date}` is the as-of date. With no period, the current month is used. The project plan and the team checklist are kept per month (`{period} - {title}.md`) and the documentation audit report per date (`{date} - {title}.md`), so earlier ones stay as history. Types named by `{date}` (change request, meeting minutes, documentation audit report) need `--as-of` set to the date of the event. A week starts on `project.week_start` (default Monday) and is named by the ISO week of its fourth day.


## Front matter

Every document starts with YAML front matter.

| Key | Meaning |
|---|---|
| `title` | the document title: the short label the catalogue shows; the first heading may add the item (`Change request {{id}} - {{title}}`). Where the template already writes the type name (`Work order - {{title}}`), fill `{{title}}` without it (`Login`, not `Work order - Login`) |
| `type` | the doc type id; the checks are chosen by it |
| `project`, `manager` | from the config |
| `period` | `YYYY-MM` or `YYYY-Www`; on every type whose template has it (periodic types and the roadmap) |
| `template_version` | copied from the template |
| `status` | `draft` or `finished` |
| `last_updated` | `YYYY-MM-DD` |
| `checks` | the template's checks; present in drafts, removed by Finish |
| `source_hashes` | written when a draft is made (hashes of `generated_from` registers and `quoted_settings`); replaced by Finish only after the user chose to refresh or to finish anyway |
| `code_ref` | documents read from code: the commit hash the code was read at (quoted) |
| `editor` | the roster slug of the person editing the draft (`SKILL.md`, Documents, Editor) |
| `covers_from`, `covers_to` | release notes only: where the covered range starts and ends (`references/release-notes.md`) |
| `based_on` | in a template override only: `<type>@<version>` |
| `lang`, `dir`, `translation_of`, `source_hash` | a translation only: its language code, `ltr` or `rtl`, the original's path relative to `paths.documents`, and the 8-character hash of the original's body when it was translated (quoted). A translation has no `checks` and no `source_hashes`. |

A translation is a file next to its original, named `<name>.<lang>.md` (for example `2026-03 - Status report.xx.md`). It is a translation when its front matter has `translation_of`. Templates do not carry these keys.

## Registers

- A register file holds a single list named after it. Each entry is one line, a YAML flow mapping: `- { id: T-014, title: ..., owner: alice, status: in-progress, due: YYYY-MM-DD }`. A multi-line entry fails validation.
- Ids are the register's prefix and a number (`T-001`, `R-001`, `I-001`, `A-001`, `D-001`, `DEC-001`, `ACT-001`, `CR-001`, `MTG-001`, `M-001`, `GL-001`, `O-001`, `B-001`, `TM-001`, `REQ-001`, `TST-001`, `ENV-001`, `PERM-001`, `FACT-001`, `LL-001`, `BEN-001`, `STK-001`, `RACI-001`, `VND-001`, `Q-001`). The prefixes are in the config under `registers.<name>.prefix`. Ids are zero-padded to at least `project.id_width` digits (default 3: `T-001`, `T-014`, and `T-1000` once the number outgrows the width), so `T-4` is a validation error that names `T-004`, the same for ids in ref fields; with `id_width: 0` nothing is padded. A padded form and an unpadded form are different ids. How a new id is chosen: `SKILL.md`, Working rules (Ids and bulk edits). The roster and capacity have no id.
- The `permissions` register's `roles` is a map of role to condition text (`roles: {customer: own orders only, admin: ""}`; an empty text means no condition). The keys are checked against `domain.roles`. A plain list of roles is still read, as roles with no condition. The view has one column per role in `domain.roles`: the condition text, or `x` for no condition.
- The optional `facts` register is the home for key/value rows that fit no other register, such as the prerequisites of test data (`item`: the thing, `value`: what it is, `owner`, `status` active or outdated). Like every register it never holds a secret value.
- The optional `benefits` register keeps the benefits and expected dis-benefits a business case identifies, one per entry: optional `effect` (`benefit` when empty, or `disbenefit`), `kind` (category), `metric`, `baseline`, `target`, `actual`, `owner`, `review_date` and `status` (planned, tracking, realised, missed or dropped).
- The optional `lessons` register keeps lessons learned across the whole project, one per entry: `phase` (free text: the part of the work it came from), `category`, `summary`, `root_cause`, `recommendation`, `owner` and `status` (open, applied or dropped). Period `retrospective` documents stay as they are; a lesson worth keeping beyond its period goes in the register.
- The optional `stakeholders` register keeps people and groups outside the delivery team (`name`, `org`, `role`, `influence`, `interest`, `expectations`, `channel`, `cadence`, `owner`, `status`), separate from `roster`. Real contact details are never stored; use a role or a channel name. `influence` and `interest` come from `vocab.stakeholder_level`; `status` comes from `vocab.stakeholder_status` (`active` or `inactive`, defaults to `active`).
- The optional `questions` register keeps questions for the client (`text`, `topic`, `owner`, `raised`, `sent_on`, `answered_on`, `answer`, `updates`, `status`). `status` comes from `vocab.question_status` (`open`, `sent`, `answered`, `dropped`). `answer` holds the facts in your own words, never the wording of a message; `updates` lists the ids the answer changed.
- The optional `raci` register keeps accountability per deliverable (`deliverable`, `responsible`, `accountable`, `consulted`, `informed`, `notes`). Values are roster slugs or role names; `accountable` is a single value.
- The optional `vendors` register keeps external suppliers and contracts (`vendor`, `item`, `contract_ref`, `owner`, `start`, `end`, `renewal`, `value`, `currency`, `status`). It holds contract references only, never contract copies or credentials. `value` is a number; `currency` follows the budget rules; `status` comes from `vocab.vendor_status` (`planned`, `active`, `ended`).
- Owners are roster slugs. The roster register has one entry per person: `slug`, `name`, `role`, and optionally `areas` (a list of the area names the person covers).
- Statuses, severities, levels and similar values must come from the config's `vocab`. An empty vocab list accepts any value. `vocab.priority_order` lists the task priority levels, most urgent first.
- Credential-like strings (a password, token, key or a link with a password) in any field are a validation error; the message names the entry and field, never the text.
- Ids and dates use the ASCII digits 0 to 9 only; a register date with a time of day (a YAML timestamp) is a validation error. Dates are `YYYY-MM-DD`. The fields that hold dates are listed per register in the config (`dates`); `months`: fields that hold a month `YYYY-MM`; `numbers`: fields that must be a number when set (an int or float, not a boolean or text such as `TBD`); `tasks` and `milestones` list `period`; the statuses that mean an entry is closed are `closed`; `pending` on `decisions` and `changes` lists the statuses that still need a decision (the Blockers table of the status report).
- Every register has an optional `origin` field (`vocab.origin`): `stated` means the user or owner said it and `proposed` means the agent suggested it and it is not confirmed.
- Optional review text: `description` (default field of risks, issues, changes and requirements) and `question` (a plain-language question for the reviewer; no register has it by default). `team-review` shows both; to use them in a register that lacks them, add the field to its `fields` (`references/extend.md`). Quote a question in a one-line entry, because an unquoted value ending in `?` is a YAML error: `question: "Which vendors?"`.
- To edit an entry: `SKILL.md`, Working rules (Edit one entry, not the file).
- Leftover git conflict markers in a register are reported before YAML parsing (`pmo/registers/<file>:<line>: merge conflict markers; resolve them first (references/git.md, Several writers)`).
- Duplicate ids are reported with each copy's file, line, label and a hint to run `renumber.py` (`duplicate id <ID>: <file>:<line> "<label>", ...; run renumber.py`).
- After any edit run `render_views.py` (`SKILL.md`, Working rules). Views are deterministic (sorted, no timestamps), so after a merge conflict in a view the fix is to render again.

## Config keys

- `skill_version`: the skill version (`metadata.version` in `SKILL.md`) that last brought `pmo/` up to date, text such as `"1.3.0"` (default `null`). Written by `setup.py` and `setup.py --update`, and by `render_views.py` when nothing is pending; a missing or older value means the project is behind; a newer one than the skill's means the skill must be updated. Do not set it by hand: older skills reject the key.
- `project.name`, `project.manager`: the project's name and its project manager (default `null`; asked at setup).
- `project.currency`: the project's currency as 3 uppercase letters (default `null`). `project.exchange_rates`: map of a foreign currency code to a positive number, the project currency units per 1 unit of it (`EUR: 1.08`; default `{}`). A budget row's optional `currency` is empty for the project currency; any other code needs a rate here, and a rate for the project currency itself is an error. A budget row may instead carry its own `rate` (project currency units per 1 unit of the row's `currency`, fixed when booked); it needs no `exchange_rates` entry and is an error on a row with no currency or the project currency. The amounts `low`, `medium`, `high`, `approved` (agreed budget), `actual` (spent) and `committed` (contracted, not yet spent) and `rate` must be numbers. Other optional budget fields: `category` (`vocab.budget_category`: capex, opex, vendor, internal), `period` (a month `YYYY-MM`), `vendor` (a `VND-` id, checked when the `vendors` register exists), `status` (`vocab.budget_status`: planned, approved, cancelled; a row without one is `planned`, and `cancelled` is closed). The budget view hides cost columns no row uses and, when `project.currency` is set, ends with a `Total (CUR)` row that converts each row by its `rate`, else `project.exchange_rates`, and leaves out cancelled rows and missing values.
- `paths.registers`, `paths.views`, `paths.house_rules`, `paths.snapshots`: folders and file as in the Folders table (defaults `pmo/registers`, `pmo/views`, `pmo/house-rules.md`, `pmo/snapshots`).
- `registers.<name>.file`, `registers.<name>.view`: the register's YAML file and its view file in the views folder (for example `tasks.yaml`, `tasks.md`).
- `registers.<name>.fields`: the list of fields an entry may hold; any other field is a validation error. `registers.<name>.enums`: field name to the `vocab` list that field's values come from (or `{from: <list>, extra: [values]}` to add values to that list).
- `registers.<name>.dates`: fields that hold a date (`YYYY-MM-DD`). `registers.<name>.months`: fields that hold a month (`YYYY-MM`). `registers.<name>.numbers`: fields that must be a number when set.
- `registers.<name>.closed`: statuses that mean the entry is closed. `registers.<name>.pending`: statuses that still need a decision. `registers.<name>.gone`: statuses of this register's entries that count as gone; the docs audit flags an open entry that points at an entry in one of them. Setting it replaces the default list `dropped`, `closed`, `superseded`.
- `registers.<name>.defaults`: a map of field to value filled in when an entry leaves the field out. `registers.<name>.defaults.status` is `planned` for `tests`, `open` for `lessons`, `planned` for `benefits`, `active` for `stakeholders`, `planned` for `vendors` and `open` for `questions`. `task` in `tests` may be one id or a list of ids.
- `vocab.<name>`: the values a field may take; an empty list accepts any value. The lists are `task_status`, `risk_status`, `issue_status`, `change_status`, `decision_status`, `action_status`, `risk_level`, `issue_severity`, `rag`, `origin`, `priority_order`, `requirement_status`, `requirement_kind`, `test_status`, `test_kind`, `environment_kind`, `environment_status`, `fact_status`, `lesson_category`, `lesson_status`, `doc_family`, `benefit_effect`, `benefit_kind`, `benefit_status`, `stakeholder_level`, `stakeholder_status`, `vendor_status`, `budget_category`, `budget_status` and `question_status`.
- `doc_types.<type>.title`, `doc_types.<type>.template`: the document's title and its template file name in the templates folder.
- `doc_types.<type>.family`: the catalogue group, one of `vocab.doc_family`: Initiating, Planning, Executing, Monitoring and Controlling, Closing (the five PMI process groups) or Product (product documentation). To add a family, add it to `vocab.doc_family`. The names follow PMI; which family a type sits in is this skill's own choice. A type without one shows "not set" in the catalogue and is flagged by the docs audit.
- `doc_types.<type>.max_heading_depth`: optional whole number 1 to 6; `structure_check.py` warns about a heading deeper than this (default: no limit).
- `doc_types.<type>.per_subproject`: `true` makes the document one per sub-project (default `false`; set on `functional-requirements`, `user-guide`, `api-reference`, `integration-guide`, `release-notes`). It needs `subprojects` and a `name` with `{subproject}` (for example `"{subproject} - {title}.md"`); `where.py` and `generate.py` then take `--subproject ID` and keep the register entries whose `subproject` field matches (`references/extend.md`).
- `doc_types.<type>.generated_from`: the registers the document is made from; a change in one makes it stale. `doc_types.<type>.quoted_settings`: optional list of dotted config paths (such as `vocab.risk_level`, `project.currency`) the document quotes; `where.py --hashes` and `generate.py` add their hashes to `source_hashes`, and a change makes a finished document stale (or a draft behind). `doc_types.<type>.stale_days`: days after which an unchanged document counts as stale (omit for never).
- `project.id_width`: minimum digits of an id number, a whole number 0 to 9 (default 3; 0 = not padded). A project at `schema_version: 1` without the key reads as 0, so an older project keeps working until it migrates (see Schema version and migrations). Lowering the width needs no rewrite; raising it needs `renumber.py --pad`.
- `project.overdue_after_days`: open risks and issues raised more than this many days ago are listed as overdue by `overdue.py`; a whole number 0 or more, `null` (default) = off.
- `project.rag_red_task_count`: number of blocked or overdue tasks that turns a status report's RAG red, a whole number 1 or more (default `3`).
- `project.rag_amber_milestone_days`: days ahead an open milestone's due date turns a status report's RAG amber, a whole number 0 or more (default `7`).
- `project.rag_amber_budget_over_percent`: percent above `approved` that stays amber in `budget-report` before turning red, a whole number 0 or more (default `10`).
- `project.stage`: `pre-project`, `active`, `closing` or `closed` (default `active`, also when missing).
- `project.week_start`: day of the week a working week starts (`monday`, `tuesday`, ..., `sunday`; default `monday`).
- `domain.lifecycle_entity`: entity name whose life cycle is described by `entity-lifecycle` (default `null`).
- `domain.roles`: list of permission roles as named in code (for example `[admin, editor, viewer]`).
- `technical.stacks`: list of stack names the project code is built on (such as `[nextjs]`).
- `technical.consumers`: list of systems or teams that call the API, one section each in `integration-guide`.
- `subprojects`: map of sub-project id (lowercase letters, digits and hyphens) to `{name, kind, stack, docs_dir}`, all optional text, `name` the display form such as `API`, `docs_dir` inside the project (default `{}`). Tag entries with a `subproject` field and `enums: {subproject: subprojects}` (`references/extend.md`); `enums: {subproject: {from: subprojects, extra: [shared]}}` also accepts the extra values.
- `registers.<name>.refs`: mapping of register field names to a target register name (e.g. `tests: tests`) or a list of register names (e.g. `related: [tasks, risks]`; an id is valid when it exists in any of them). Validation checks that referenced IDs exist in the target registers when those register files exist (with a list, against the ones that exist). `null` for a field turns its check off.
- `registers.tasks.done`: status values marking tasks as done (default `[done]`).
- `registers.tasks.blocked`: status values that count as blocked (default `[blocked]`). The RAG rule and the status-report Blockers table count status only. `overdue.py` and `health.py` also count a task as blocked while an entry in its `depends_on` (task ids; a cycle is a register error) or `dependency` (`dependencies` ids) is open.
- `registers.tasks.active`: status values marking tasks currently active (default `[in-progress]`).
- `registers.changes.accepted`: status values marking change requests as accepted (default `[approved, implemented]`).
- `languages`: `draft` (the language documents are written in, default `en`), `translations` (codes of the other languages, default none) and one block per code with `label`, `dir` (`ltr` or `rtl`) and optionally `glossary` (term list, a `.md` file inside the project with an `## Approved` and a `## Proposed` section, and an optional `## Do not translate` bullet list), `names` (a `.yaml` file inside the project with the language's wording of register text: `approved:` and `proposed:`, each register -> id -> field -> text), `digits` (ten characters for 0 to 9), `connectors` (words for `of`, `to`, `and` between two numbers) and `separators` (decimal or thousands marks); `en` has the comma by default, and a draft language other than English needs its own for parity to read its numbers. Shapes: `digits: "<ten characters for 0 to 9>"`, `connectors: { of: <word>, to: <word>, and: <word> }`, `separators: "<the marks, as one string>"`. A missing block means English only. Quote a code YAML would read as something else (`no`, `on`).
- `doc_types.<type>.translate`: `in-period` (default) or `after-close`, when translations are made. `doc_types.<type>.translations`: codes that replace `languages.translations` for the type; `[]` means none.
- `registers.tasks` and `registers.milestones` field `start` (a date, optional): the planned start; it must not be after `due`. Planned dates use plain names (`start`, `due`); `_on` names record events that happened (`done_on`).
- `registers.tasks` and `registers.goals` field `parent` (one id of the same register, optional): the entry this one is part of. A cycle or an unknown id fails validation. Views list a child right after its parent, marked `↳`.
- `registers.goals` field `wbs` (text of dot-separated numbers like `"1.2"`, optional): works like the tasks `wbs`, and a goal and a task may not share one; the `scope-wbs` document uses it in its WBS tree.
- `registers.tasks` field `done_on` (a date, optional): when a task was finished or dropped.
- `doc_types.<type>.generator`: `true` to use `generate.py` to pre-fill the document, `false` or `null` to draft via agent. Generators write English only: `generate.py` exits 2 when `languages.draft` is not `en`.
- `doc_types.<type>.publish`: `false` excludes the doc type from publishing (e.g. internal audit reports).
- `doc_types.<type>.when`: text explaining the event or rhythm when the document is made.
- `doc_types.<type>.regenerate`: guidance on when and how to regenerate the document.
- `publish.mode`: `none` (default), `folder` (folder inside project), or `repo` (root of another local git repo).
- `publish.path`: publish target path relative to project root or absolute (`repo` mode).
- `publish.url`: optional web URL prefix used when printing published links.
- `publish.layout`: map of doc type to a subfolder of the target; a type not listed stays at the top (default `{}`).
- `publish.name_prefix_by_lang`: map of language code to a prefix for the published file name, for example `en: "EN - "`; a document's code is its `lang`, or the draft language (default `{}`).
- `schedule`: optional list of entries recording scheduled recipes and times (e.g. `[{ recipe: weekly-status, when: "Mon 08:00" }]`) to record what runs unattended; see `references/schedule.md`. `release-notes` and `team-review` are not schedulable (a person is present or reads the result).

## Schema version and migrations

`schema_version` in `pmo/config.yaml` is `2` (new projects and the default config). A script or tool that finds a newer `schema_version` than it knows exits 2.

Version 2 made zero-padded ids the default (`project.id_width: 3`). A config at `schema_version: 1` that has no `project.id_width` is read as `id_width: 0`, so a project made before version 2 still renders clean (`tests/test_upgrade.py`). To move it: `python3 ${CLAUDE_SKILL_DIR}/scripts/migrate/0001_pad_ids.py` pads every id (it is `renumber.py --pad`, with the same summary and question) and then sets `schema_version: 2`. To keep unpadded ids instead, write `project: {id_width: 0}` and `schema_version: 2` in the config by hand. `setup.py` reports a due migration. Run it with `setup.py --update`: the migration scripts are not pre-approved, so a direct run asks for permission.

Version 2 also renamed the `priorities` register to `goals` (a task's priority is its urgency level; a goal is an output with acceptance criteria): file `goals.yaml`, view `goals.md`, id prefix `GL`, entry field `objectives` (was `goals`). Until `python3 ${CLAUDE_SKILL_DIR}/scripts/migrate/0002_goals_register.py` has run, the skill does not read `priorities.yaml`. The script renames the file, the config names, the ids (the unpadded `P-1` becomes `GL-001`, padded to `project.id_width`), the `source_hashes` keys of documents and moves their recorded hashes along; it asks nothing and can be repeated. `0003_status_report_heading.py` renames the status report heading `## Risks and issues` to `## Risks and issues: changes since last report` in the project's own status report templates (`pmo/templates/status-report.md` and copies of it, translations left out), so that `generate.py` finds the section; it prints one line per file changed. By hand, `0002` and `0003` run before `0001` (the order `setup.py --update` uses): `0001` is the only one that sets `schema_version`, and it does so last, so a failure leaves the project at version 1 and a rerun redoes the rest. Together they are the one step from version 1 to 2.

When a format changes again (a breaking change, which waits for a major version), the release adds the next `scripts/migrate/NNNN_<what>.py`:

- Scripts are numbered in order and a project at version N runs every script after N (`setup.py` holds the explicit list per version and the order). Version 2 is one step made of several scripts (`0001_pad_ids.py` sets `schema_version: 2`, the others do not touch it).
- A script works on the project folder it is given, changes only files inside it, and sets `schema_version` last, so a failed run can be repeated.

## Views and catalogue

- A task's `priority` is its urgency level (a value of `vocab.priority_order`); its optional `goal` is the id of the goals entry it belongs to (`refs` checks it). The goals view lists each goal's tasks with a done count, and the project plan shows it per goal.
- Register views (`pmo/views/<name>.md`) summarize each register, listing entries by id number (registers without ids keep file order; the tasks view sorts by priority, then id number; the risks view sorts open risks by rating score then `raised`, then closed risks by id).
- When `risks` includes `probability` and `impact`, the risks view adds a view-only `rating` column right after `impact` (`not set` when either value is missing or not in `vocab.risk_level`). From the 1-based positions `p` and `i` in `vocab.risk_level` (of length `n`), `score = p * i` and `ratio = score / (n * n)`: `1` is `Critical`, `0.5` or more is `High`, `0.3` or more is `Medium`, else `Low`. Open risks come first (highest score first, `not set` after rated ones, oldest `raised` with missing last, then id number), followed by closed risks (`registers.risks.closed`) by id number.
- The catalogue view (`pmo/views/catalogue.md`) is rendered by `render_views.py` from `doc_types` in `pmo/config.yaml`. It lists doc type, title, made by (`generator` or `agent`), when to make it, regenerate guidance, stale period, and publish status.
- The timeline view (`pmo/views/timeline.md`) is a Mermaid gantt of tasks (a bar from `start` to `due`; `due` alone is a one-day bar), milestones and goals (points on `due`). Entries with no `due` are listed below the chart. `timeline.md` is a reserved view name.

## RAG status

Status reports show RAG (Red / Amber / Green) as `pmo_common.rag` computes it (a house rule can replace it; see `weekly-status.md`). Red and Amber use the vocab positions `vocab.rag[2]` and `[1]`:
- `Red`: a top-priority task (`vocab.priority_order[0]`) is blocked or overdue, a milestone is overdue, or `project.rag_red_task_count` (default `3`) or more tasks are blocked or overdue.
- `Amber`: any task is blocked or overdue, an open issue has one of the two highest severities, an open risk has the highest impact, or a milestone is due within `project.rag_amber_milestone_days` (default `7`) days.
- `Green`: none of these.

`budget-report` compares the forecast total with the approved total (`vocab.rag` by position): green when not above approved, amber when over by at most `project.rag_amber_budget_over_percent`% (default `10`), else red (`not set` when either total is missing).

## Scripts

Run from the project root, or pass `--project DIR`. Every script answers `--help`, needs Python 3.10 or newer, and reads and writes UTF-8. An unexpected error prints one `ERROR` line and exits 2; set `PMO_DEBUG=1` to see the traceback.

| Command | What it does | Exit codes |
|---|---|---|
| `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py [--name TEXT] [--manager TEXT] [--priority-order LIST] [--week-start DAY] [--stage STAGE] [--launcher]` | creates the config, house rules, empty registers and documents folder; never overwrites. On an existing project it writes nothing and says whether `pmo/` is behind the skill | 0 ok, 1 the new registers failed validation, or `pmo/bin/pmo` exists and differs from the skill's, 2 usage, a `schema_version` or `skill_version` newer than the skill, or config paths that leave the project |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --update [--dry-run]` | brings an existing project up to date, in this order: due migrations, missing `pmo/inbox/` files and `pmo/.gitignore` entries (never overwrites), the launcher (replaced when it differs), old register quoting, the views, then `skill_version`. `--dry-run` lists the changes and writes nothing. Stops at the first failure and leaves `skill_version` unset, so a rerun redoes the rest | 0 done (or listed), 1 the registers failed validation, or a file in the views folder that the skill did not write (checked first, nothing is updated), 2 usage, nothing to update (no config), a `schema_version` or `skill_version` newer than the skill, a config the skill refuses, a `skill_version` that cannot be written, or a migration that failed (its own exit code; a failed requote returns `register.py`'s) |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --permissions [--yes]` | lists the Claude Code allow rules for the skill's own scripts (some of them write inside the project); `--yes` adds them to `.claude/settings.local.json` and that file to `.gitignore` (ask the user first) | 0 ok, 2 usage or a settings file that cannot be read |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py <type> [period] [--week] [--as-of DATE] [--hashes] [--title TEXT] [--lang CODE] [--subproject ID]` | paths and settings of one doc type; `--hashes` adds the `source_hashes` line Finish records; `--lang` gives a translation's paths and `source_hash`. Without a type: `--vocab` prints the status, level, kind and priority words in use, `--delta` what changed since the latest snapshot | 0 ok, 2 usage, a config the skill refuses, or a template that is not UTF-8 text |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/generate.py <type> [period] [--week] [--as-of DATE] [--subproject ID] [--title TEXT] [--task ID] [--milestone ID] [--from DATE] [--to DATE] [--stdout]` | pre-fills a document from registers for generator doc types (`--task` is for `work-order` only; `--milestone`, `--from` and `--to` are for `stage-plan` and `gate-review` only); never overwrites | 0 ok, 1 validation errors, 2 usage, invalid doc type, unknown task or milestone, a stage window that is missing, invalid or longer than 120 months, a non-English draft language, or a config the skill refuses, 3 the document already exists |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/finish.py [--as-of DATE] <file>` | Finish steps 5 to 7 on one draft: removes HTML comments and the `checks:` block, runs the structure check, then sets `status: finished` and `last_updated`; on errors it changes nothing | 0 finished, 1 the check found errors or the document is not a draft, 2 usage, a config the skill refuses, or a file that is missing or outside the project |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/render_views.py [--check]` | validates every register and writes the views; with `--check` it writes nothing, also fails when a view on disk is stale, and prints one line naming `setup.py --update --dry-run` when the project is behind the skill. A writing run on a project behind the skill (`skill_version`) also adds the missing `pmo/inbox/` files and the `.me` line of `pmo/.gitignore`, sets `skill_version` when nothing else is pending, and lists what is pending (launcher, old quoting); when a migration is due (`schema_version` behind) it validates, writes nothing and names `setup.py --update --dry-run` | 0 valid and current, 1 validation errors, stale views, or a file in the views folder this script did not write (never overwritten: move or rename it), 2 usage, a `schema_version` newer than the skill (a `skill_version` newer than the skill, on a writing run only), config paths that leave the project, or a views folder that cannot be written |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/register.py set <register> <key> FIELD=VALUE [...]` | updates fields on one existing register entry (`slug` for `roster`, `<period>/<person>` for `capacity`) and runs register validation before writing; leaves other lines and comments untouched | 0 updated (or unchanged), 1 validation error or unreadable register, 2 usage, missing register or entry, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/register.py requote [--apply]` | rewrites register lines that use old quoting (dry run without `--apply`); a line with a trailing comment stays as it is, and so does a file whose data would change | 0 done or listed, 1 an unreadable register, 2 usage or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/renumber.py [<ID>] [--line FILE:N] [--apply] [--rewrite FILE:N=NEW-ID]... [--keep FILE:N[=OLD-ID]]...` or `renumber.py --pad [--yes]` | fixes duplicate ids after a merge; dry run shows keepers, new ids and references, `--apply` rewrites confirmed references and updates views; `--pad` pads every id with fewer digits than `project.id_width` in registers, documents, translations, views, snapshots and names files (never inside code fences), prints counts per register, asks one yes or no (`--yes` skips it; without a terminal and without `--yes` it stops after the summary), keeps the recorded hashes of current documents current, and is safe to repeat | 0 no duplicates or views written, 1 duplicates remain or unreadable registers, 2 usage errors, unconfirmed references, `--pad` without a yes, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/migrate/0001_pad_ids.py [--yes]` | moves a `schema_version: 1` project to 2: `renumber.py --pad` to width 3 (or the project's `id_width`), then sets `schema_version: 2` | 0 migrated or already version 2, 1 registers invalid afterwards, 2 usage or nothing confirmed |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/migrate/0002_goals_register.py` | renames the `priorities` register to `goals`: file, config names, ids `P-n` to `GL-n` (not inside URLs), entry field `goals` to `objectives`, `source_hashes` keys; asks nothing, safe to repeat | 0 migrated or nothing to do, 1 registers invalid afterwards, 2 usage, a config the skill refuses, or both `priorities.yaml` and `goals.yaml` exist |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/migrate/0003_status_report_heading.py` | renames the old status report heading in the project's template overrides; asks nothing, safe to repeat | 0 done or nothing to do, 2 usage or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/publish.py [--apply] [--only invalid] [--overwrite REL]... [--include REL]... [--as-of DATE]` | lists candidates (states new, unchanged, conflict, stale, invalid) or copies finished documents into `publish.path`; dry run without `--apply` (`--only invalid` lists just the invalid files) | 0 ok / dry run clean, 1 uncopied conflict or stale documents remaining, or an invalid document, 2 usage, invalid target, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/structure_check.py [--suggest] [--dashes] [files]` | checks documents against their template (default: every document); `--suggest` hints at missing headings; `--dashes` lists look-alike dashes (en dash, em dash, minus sign) in ids instead | 0 clean (warnings allowed), 1 findings, 2 usage or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/parity_check.py [files]` | checks that a translation has the same headings, tables, ids, numbers, list items and ticked boxes as its original (default: every translation) | 0 all match or none found, 1 a difference or a pair that cannot be compared, 2 usage or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/docs_audit.py [--as-of DATE] [--closing]` | front matter, stale, old, broken-link, template/playbook drift, translation-behind, parity, glossary-ID, names-file and `registers_xref` checks; `--closing` reports what blocks setting `project.stage` to `closed` | 0 clean, 1 findings, 2 usage or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/overdue.py [--as-of DATE] [--days N]` | overdue tasks, actions and milestones, open risks and issues, those open past the limit when set, vendor renewals and ends | 0 ok, 2 usage, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/health.py [--as-of DATE]` | one-screen summary: RAG with reason, open, overdue and blocked counts, entries per register, stale documents; writes nothing | 0 ok, 2 usage, an unreadable register, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/snapshot.py [--as-of DATE]` | writes `<paths.snapshots>/<date>.json` (default today, replaced when it exists): each register's hash and the id and status of every task, risk, issue and action; prints the path | 0 ok, 2 usage, an unreadable register, or a config the skill refuses |
| `python3 ${CLAUDE_SKILL_DIR}/scripts/team_review.py [--csv] [--lang CODE] [--import FILE.csv]` | per-person review checklist of open entries with description and question (Markdown, or CSV with `--csv`; `--lang` takes them from the language's names file); `--import` prints the status changes a reviewer's CSV proposes and writes nothing | 0 ok, 2 usage, an unreadable import file, or a config the skill refuses |


## Launcher

The project launcher `pmo/bin/pmo` is a POSIX `sh` script (`#!/bin/sh`, `set -eu`) copied by `setup.py` (`setup.py --launcher` replaces a launcher that differs from the skill's). It dispatches to any skill script: `pmo/bin/pmo <script> [args]`. It sets the project root from its own location and passes `--project <root>` to the script.

Lookup order:
1. `$PMO_DOCS_SKILL` environment variable if set. Must contain `SKILL.md` and `scripts/`; exits 2 if set but invalid.
2. Project skill folders: `.claude/skills/pmo-docs`, `.agents/skills/pmo-docs`, `.github/skills/pmo-docs`, `.cursor/skills/pmo-docs`, `.gemini/skills/pmo-docs`.
3. Claude plugin cache: newest version under `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/cache/` (compared by `plugin.json` semver version).
4. User skill folders: `~/.claude/skills/pmo-docs`, `~/.agents/skills/pmo-docs`, `~/.copilot/skills/pmo-docs`, `~/.cursor/skills/pmo-docs`, `~/.gemini/skills/pmo-docs`.

A candidate folder counts only when it contains `SKILL.md` and `scripts/`. If none is found, the launcher prints `pmo-docs not found: set PMO_DOCS_SKILL` to stderr and exits 2.

Exit codes:
- 2: bad script name (must match `[a-z_]+` and exist under `<skill>/scripts/<script>.py`), invalid `$PMO_DOCS_SKILL`, or skill not found.
- The underlying script's exit code passes through (0 ok, 1 findings/stale, 2 error).

`structure_check.py` takes the checks from the winning template, never from the draft. It reports an error for a missing or out-of-order heading, changed table columns, a leftover `{{placeholder}}`, an HTML comment (only when the status is not `draft`), a repeated id in one table, or a declared check that fails (including one that names a section the document lacks). It warns about an HTML comment in a draft, a missing or different `template_version`, extra `##` sections and empty tables. A document whose `template_version` is lower than the template's gets a warning, not an error, for a missing heading and for a declared check that names a missing section; update it to the newest template.

Migrating an old document: run `structure_check.py --suggest <file>` (it writes nothing). Each `hint` line names a missing template heading, in template order, and an unexpected heading at the same place that looks like a rename; add the heading or rename the old one, keep the old text under it, then run the check again without `--suggest`.

Migrating weekly documents: an old front-matter `period` that holds only the month (`2026-03`) must be rewritten to the week label (`2026-W10`, the ISO week of the week's fourth day) before `docs_audit.py` and the stale checks can place the document.

Migrating the agent permissions: an old `.claude/settings.json` (or `settings.local.json`) that allows `python3 pmo/tools/*.py` should be updated by running `setup.py --permissions` (which writes scoped per-script allow rules for the launcher), or every script asks for permission. Never allow a wildcard `Bash(pmo/bin/pmo:*)`, which would also pre-approve `publish --apply`, `setup`, and `renumber`.
