# Scripts, launcher, commands and recipes reference

This page specifies the scripts shipped with the `pmo-docs` skill, the project launcher, the Claude Code slash commands, and the named recipes. Per-script flags are owned by each script's `--help`; exit-code details and full launcher lookup rules are owned by [`conventions.md`](../../skills/pmo-docs/references/conventions.md); agent behaviour rules are owned by [`SKILL.md`](../../skills/pmo-docs/SKILL.md).

## Scripts

Every script lives in `skills/pmo-docs/scripts/` inside the installed skill folder, requires Python 3.10 or newer (standard library plus vendored PyYAML), reads and writes UTF-8, and accepts `--project DIR` (defaults to the current working folder) and `--help`.

Common exit codes: `0` on success, `1` on validation or check findings, `2` on usage errors, refused configuration, or unexpected errors. Set `PMO_DEBUG=1` to print a full traceback on unexpected errors.

| Script | Purpose |
| --- | --- |
| `setup.py` | Create a new `pmo/` folder (never overwrites); inspect whether an existing project is behind the skill; with `--update`, bring an existing `pmo/` up to date (`--update --dry-run` lists changes without writing); with `--launcher`, write or replace `pmo/bin/pmo`; with `--permissions`, show or write `.claude/settings.local.json` allow rules. |
| `render_views.py` | Validate every register against `pmo/config.yaml` and render Markdown views, `pmo/views/catalogue.md` and `pmo/views/timeline.md`; a writing run also deletes generated views whose register file is gone. With `--check`, writes nothing and exits `1` on validation errors or stale views. Prints a non-blocking `note:` on stderr when valid registers have entries using old quoting (naming `register.py requote`). Never overwrites a file in `pmo/views/` that it did not generate: it exits `1` and names the file. |
| `register.py` | `set`: update fields on one existing register entry (by id, `slug` for `roster`, or `<period>/<person>` for `capacity`), validating before writing. `requote`: preview or apply double-quoting to older unquoted open-text entries. |
| `where.py` | Print `key: value` paths and metadata for a doc type (document path, winning template, `template_version`, `drift`, `generated_from`, `window`, `translations`). `--template [--lang CODE]` prints the template localized in the draft or given language; `--hashes` adds `source_hashes` (or `source_hash` with `--lang CODE`); `--delta` (no type) lists register changes since the latest earlier snapshot; `--vocab` prints vocabularies. |
| `generate.py` | Pre-fill a document from registers for doc types with `generator: true`, in the draft language, recording `generated_with` in front matter. Takes `--entry ID` for one-per-entry types (`doc_types.<type>.entry`), `--task ID` for `work-order`, `--milestone ID` for `stage-plan`/`gate-review`, and `--from`/`--to` for `stage-plan`/`gate-review`/`retrospective`. Never overwrites an existing file (exits `3`). With `--check FILE`, reruns with the document's `type`, `period` and `generated_with`, compares only generated sections (any text is accepted where the generator leaves a `{{...}}` blank), writes nothing, and exits `0` in sync, `1` on differences or validation errors, or `2` on a translation or when `generated_with` is missing. Exits `2` when `languages.draft` has no strings file. |
| `finish.py` | Run Finish steps 5 to 7 on one draft: strip HTML comments (outside code fences) and the `checks:` block, run the structure check, and set `status: finished` and `last_updated` only when the structure check passes with zero errors. |
| `query.py` | Print entries of one register (`--register NAME`) or all (`--all`) as a table or ids, filtered by owner, status, open or closed, period, overdue, blocked (tasks only), tag, sub-project, priority or goal. |
| `health.py` | Print a one-screen health summary: RAG with reason, open, overdue and blocked counts, entries per register, stale documents. |
| `portfolio.py` | Print one Markdown roll-up table across `--projects DIR [DIR ...]` (project name, stage, RAG, overdue tasks, open High/Critical risks, next open milestone, stale documents). Reads only the named folders and ignores `--project`. Not pre-approved. |
| `snapshot.py` | Write `<paths.snapshots>/<date>.json` containing each register's hash plus ids and statuses (no text) for tasks, risks, issues and actions, plus `git_head` / `git_heads` commit ids where there are git repositories. Replaces the same day's file if run again. `generate.py` also reads these files (module `snapshot`) for the Trend section of the status report. |
| `overdue.py` | Print Markdown tables of overdue tasks, open actions past due, milestones overdue or due soon, open issues, open risks, blocked tasks, tasks with no due date, risks and issues open past the limit (when `project.overdue_after_days` is set) and vendor renewals or contract ends (when the vendors register exists). |
| `read_sheet.py FILE` | Print a `.csv`, `.tsv` or `.xlsx` sheet as a Markdown table for spreadsheet intake (`--sheet NAME`, `--max-rows N`; `--project DIR` refuses a file outside the project, and `pmo/bin/pmo` always passes `--project`). Flags dates and numbers it cannot read and never fixes them. Takes `FILE` instead of reading `pmo/`. |
| `export.py` | `--csv`: write one UTF-8 CSV (with BOM) per existing register; `--xlsx`: write `workbook.xlsx` (Summary formulas, Tasks, Milestones, RAID, Budget, one tab per other non-empty register). `--register NAME` limits CSV to one register; `--out DIR` (inside the project) replaces `paths.exports`. Overwrites only files listed in `<out>/.generated`; exits `2` before writing when another file is in the way. |
| `team_review.py` | Print a per-person review checklist of open entries (and Proposed glossary rows) as Markdown (with a `## New tasks` hint) or CSV (`--csv`, with a blank `tasks,new` template row; `--lang CODE`). `--import FILE.csv` previews status changes, answers and proposed new tasks (`register=tasks`, `id=new`, `title`) from a filled-in CSV without writing. |
| `glossary_terms.py` | With `FILE`, list repeated 1- to 3-word domain terms in a draft missing from `--lang CODE`'s glossary, either language's strings file, roster slugs/names and stopwords (`count<TAB>term`, default `--min-count 3`). Without `FILE`, `--check` flags missing/malformed/duplicate IDs, duplicate or conflicting terms and `Do not translate` overlaps (exit `1` on findings), `--next-id` prints the next free `G-nnn` ID and unnumbered-row suggestions, and `--group` groups `Approved` by `Note` and `Proposed` by `Seen in`. Read-only. |
| `scaffold.py` | Preview or create a starting template override (`--override TYPE`, localized to `languages.draft` with `based_on`), custom doc type template (`--doc-type NAME`), stack file (`--stack NAME`) or project strings file (`--strings CODE`), plus any `pmo/config.yaml` snippet. Dry run by default; `--apply` writes inside the project and never overwrites (exits `3`). Not pre-approved. |
| `renumber.py` | Resolve duplicate register ids after a git merge (dry run by default; `--apply` rewrites duplicates, confirmed references and views). `--pad` pads short ids to `project.id_width`, in names files too. |
| `publish.py` | List finished documents ready to publish (dry run by default: states `new`, `unchanged`, `conflict`, `stale`, `invalid`). `--apply` copies eligible documents to `publish.path`. `--only invalid` lists only invalid documents. |
| `structure_check.py` | Check one or more documents (default: all documents) against their winning template's headings, table columns, placeholders, comments and declared checks; a document with an older `template_version` gets warnings, not errors, for sections it lacks or differing table columns. `--suggest` hints at renamed headings; `--dashes` checks for non-ASCII dashes in ids. |
| `parity_check.py` | Check that each translation (default: all translations) matches its original in heading levels and order, table columns and rows, ids, numbers, list items and ticked boxes. |
| `docs_audit.py` | Run the mechanical documentation audit: front matter, structure, stale and behind documents, old documents, broken links, override drift, missing or behind translations, parity, glossary ids, names files, register cross-references, registry integrity (missing or orphan templates, unset `family`, schedule playbooks) and unused strings keys. `--closing` lists only items blocking `project.stage: closed`. |

### What each script writes

| Script | Writes |
| --- | --- |
| `setup.py` | `pmo/` files (none on inspect or `--dry-run`); `.claude/settings.local.json` and `.gitignore` only with `--permissions --yes`. |
| `render_views.py` | `pmo/views/*.md` (and on a behind project without due migrations: missing `pmo/inbox/` files, `.me` in `pmo/.gitignore`, and `skill_version` when nothing else is pending). |
| `register.py` | `set`: one line in the target register. `requote --apply`: every old-quoted line in any register. |
| `where.py` | None (read-only). |
| `generate.py` | One new document file under `paths.documents` (none with `--stdout`). |
| `finish.py` | The named draft file (unchanged on error). |
| `snapshot.py` | One JSON file under `paths.snapshots`. |
| `overdue.py` | None (read-only). |
| `health.py` | None (read-only). |
| `portfolio.py` | None (read-only; reads only the folders passed to `--projects`). |
| `query.py` | None (read-only). |
| `read_sheet.py` | None (read-only). |
| `export.py` | CSV files or `workbook.xlsx` and the `.generated` list under `paths.exports` (or `--out`). |
| `team_review.py` | None (read-only). |
| `glossary_terms.py` | None (read-only). |
| `scaffold.py` | One new file under `paths.templates`, `<paths.playbooks>/stacks/` or `pmo/i18n/` (only with `--apply`; never overwrites). |
| `renumber.py` | Registers, confirmed references, documents, views, snapshots and names files (only with `--apply` or confirmed `--pad`). |
| `publish.py` | Target files in `publish.path` (only with `--apply`). |
| `structure_check.py` | None (read-only). |
| `parity_check.py` | None (read-only). |
| `docs_audit.py` | None (read-only). |

### Migration scripts (`scripts/migrate/`)

Migration scripts move a project between `schema_version` values. `setup.py --update` runs due migrations automatically in order. Run by hand, `0002` and `0003` run before `0001` (because `0001` sets `schema_version: 2` last).

| Script | Purpose |
| --- | --- |
| `migrate/0001_pad_ids.py` | Pad short register ids to `project.id_width` (default `3`), then set `schema_version: 2`. |
| `migrate/0002_goals_register.py` | Rename legacy `priorities.yaml` to `goals.yaml`, update config keys, rename `P-n` ids to `GL-n` (not inside URLs) and update `source_hashes` keys. |
| `migrate/0003_status_report_heading.py` | Rename `## Risks and issues` to `## Risks and issues: changes since last report` in project status-report template overrides. |

### Inspecting flags

Run any script with `--help` (directly or through the launcher) to list its full options and defaults:

```sh
pmo/bin/pmo where --help
pmo/bin/pmo docs_audit --help
```

## Project launcher (`pmo/bin/pmo`)

`setup.py` writes a POSIX `sh` launcher at `pmo/bin/pmo` (mode `755`). Commit this file to the project repository so teammates and scheduled jobs can run scripts without hard-coding the skill installation path.

- **Syntax:** `pmo/bin/pmo <script> [args...]`
- **Script name:** stem of a Python file in `skills/pmo-docs/scripts/` matching `[a-z_]+` (without `.py`), for example `render_views`, `where`, `overdue`, `docs_audit`.
- **Behaviour:** resolves the project root from its own path, passes `--project <root>`, locates the installed skill folder, and executes `<skill>/scripts/<script>.py`.
- **Skill lookup order:** `$PMO_DOCS_SKILL` environment variable, then project skill folders, then Claude plugin cache (newest semantic version), then user skill folders. Exact candidate paths are listed in [`conventions.md`](../../skills/pmo-docs/references/conventions.md) (Launcher).
- **Environment variables read:** `PMO_DOCS_SKILL`, `HOME`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME`.
- **Exit codes:** `2` if `<script>` is invalid, `$PMO_DOCS_SKILL` is set to a folder lacking `SKILL.md` and `scripts/`, or no installed skill is found; otherwise the underlying script's exit code passes through.
- **Warning:** Do not grant an agent a wildcard allow rule such as `Bash(pmo/bin/pmo:*)`; that would pre-approve destructive or write-capable invocations (`publish --apply`, `setup`, `renumber`). Use `setup.py --permissions` for scoped rules.

Example:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo where status-report 2026-03 --hashes
pmo/bin/pmo overdue --as-of 2026-03-15
```

## Slash commands (Claude Code)

When installed as a Claude Code plugin, `pmo-docs` exposes two user-only slash commands (`disable-model-invocation: true`; the agent never invokes them on its own).

| Command | Purpose | Equivalent without the plugin |
| --- | --- | --- |
| `/pmo-docs:init` | Interactive project office setup (writes `pmo/` after confirmation). | Ask the agent to "set up a project office" or run `setup.py`. |
| `/pmo-docs:publish` | Show the publish dry-run listing and copy finished documents after confirmation. | Ask the agent to publish, or run `pmo/bin/pmo publish` then `--apply`. |

## Named recipes

A recipe is a named request with fixed inputs and a dedicated playbook in `skills/pmo-docs/references/`. Recipes may draft documents and propose register updates, and never finish, publish or commit on their own.

| Recipe | Purpose | Schedulable | Playbook |
| --- | --- | --- | --- |
| `weekly-status` | Draft the weekly status report from current registers and git history. | Yes | [`weekly-status.md`](../../skills/pmo-docs/references/weekly-status.md) |
| `monthly-status` | Draft the monthly status report from current registers and snapshots. | Yes | [`monthly-status.md`](../../skills/pmo-docs/references/monthly-status.md) |
| `month-start` | Start of month: carry over the registers and draft the project plan and team checklist (the capacity plan is offered). | Yes | [`month-start.md`](../../skills/pmo-docs/references/month-start.md) |
| `overdue-report` | Draft an overdue report from `overdue.py` output and open register entries. | Yes | [`overdue-report.md`](../../skills/pmo-docs/references/overdue-report.md) |
| `docs-audit` | Run `docs_audit.py` and draft a documentation audit report. | Yes | [`docs-audit.md`](../../skills/pmo-docs/references/docs-audit.md) |
| `team-review` | Generate a per-person review checklist (Markdown or CSV) or preview a returned CSV with `--import`. | No | [`team-review.md`](../../skills/pmo-docs/references/team-review.md) |
| `work-order` | Draft a work order listing open tasks per person ordered by priority and due date. | No | [`work-order.md`](../../skills/pmo-docs/references/work-order.md) |
| `stage-plan` | Draft a stage plan for one delivery stage (dates or end milestone), pre-filled by `generate.py`. | No | [`stage-plan.md`](../../skills/pmo-docs/references/stage-plan.md) |
| `release-notes` | Draft release notes for one period from git history. | No | [`release-notes.md`](../../skills/pmo-docs/references/release-notes.md) |

## Related

- How-to: [Draft and finish a document](../how-to/draft-and-finish-a-document.md), [Audit your documents and fix findings](../how-to/audit-your-documents.md), [Update pmo-docs and bring pmo/ up to date](../how-to/update.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Canonical terminology and normative rules: [`GLOSSARY.md`](../../GLOSSARY.md), [`SKILL.md`](../../skills/pmo-docs/SKILL.md), [`conventions.md`](../../skills/pmo-docs/references/conventions.md)
