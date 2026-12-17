# Configuration reference (`pmo/config.yaml`)

This page specifies the top-level sections, keys and publish modes of `pmo/config.yaml` (`schema_version: 2`). Default values, per-register field lists and vocabulary lists are owned by [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) and are not duplicated here.

## Merge and validation rules

`pmo/config.yaml` is sparse: include `schema_version` and only the keys whose values differ from [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml).

- **Merge semantics:** maps merge recursively, lists replace the default list as a whole, and `null` removes a default map entry.
- **Refused configuration (exit `2`):** every script refuses a missing `pmo/config.yaml`, invalid UTF-8 or YAML, wrong value types, a missing `paths` key, a `schema_version` newer than the skill supports, or any configured path, `doc_types.<type>.name` or `title` that leaves the project folder (absolute paths, `..`, symlinks outside the project, `.git`, or `/` / `\` in `name` or `title`). The only exception for paths outside the project is `publish.path` when `publish.mode: repo`.
- **Unknown keys (exit `2`):** `render_views.py`, `generate.py`, `register.py`, `renumber.py`, `setup.py --update`, `glossary_terms.py` and `parity_check.py` also refuse unknown nested keys under `project.*` or `registers.<name>.*`.

## Top-level metadata

| Key | Type | Description |
| --- | --- | --- |
| `schema_version` | integer | Config and register schema version. Required; current value is `2`. |
| `skill_version` | string or `null` | Skill version (`metadata.version` in `SKILL.md`) that last brought `pmo/` up to date. Written by `setup.py`, `setup.py --update` and writing runs of `render_views.py`; do not edit by hand. |

## `project`

| Key | Type | Description |
| --- | --- | --- |
| `project.name` | string | Project name written into document front matter. Set during setup. |
| `project.manager` | string or `null` | Project manager name written into document front matter. Optional in `pre-project` stage. |
| `project.stage` | string | Lifecycle stage: `pre-project`, `active`, `closing` or `closed`. |
| `project.week_start` | string | First day of the working week (`monday` through `sunday`). Controls weekly windows and ISO week naming (named by the fourth day of the week). |
| `project.id_width` | integer (`0`–`9`) | Minimum digits in numeric ids (`3` produces `T-001`; `0` disables zero-padding). Numbers with more digits (such as `T-1000`) remain valid. |
| `project.overdue_after_days` | integer (`0` or more) or `null` | Open risks and issues raised more than this many days ago are listed as overdue in the overdue report. `null` (the default) turns the list off. |
| `project.rag_red_task_count` | integer (`1` or more) | Number of blocked or overdue tasks that turns a status report RAG `red` (default `3`). |
| `project.rag_amber_milestone_days` | integer (`0` or more) | Days ahead an open milestone's due date turns a status report RAG `amber` (default `7`). |
| `project.rag_amber_budget_over_percent` | integer (`0` or more) | Maximum percentage over `approved` that stays `amber` in `budget-report` before turning `red` (default `10`). |
| `project.currency` | string or `null` | 3-letter uppercase currency code (for example `USD`) used when a budget entry leaves `currency` empty. |
| `project.exchange_rates` | map (`code: number`) | Project currency units per `1` unit of each foreign currency used in `budget.yaml` and `vendors.yaml` (positive numbers only). A budget row's own `rate` replaces them for that row. Must not include `project.currency` itself. |

## `paths`

All paths are relative to the project root and must stay inside the project folder.

| Key | Description |
| --- | --- |
| `paths.registers` | Folder holding register YAML files. |
| `paths.views` | Folder holding generated Markdown views and `catalogue.md`. |
| `paths.templates` | Folder holding project template overrides. |
| `paths.playbooks` | Folder holding project playbook overrides and custom stack files (`stacks/`). |
| `paths.documents` | Folder holding draft and finished documents. |
| `paths.snapshots` | Folder holding Finish snapshot JSON files (`<YYYY-MM-DD>.json`). |
| `paths.exports` | Folder holding CSV and XLSX files written by `export.py` (default `pmo/exports`). |
| `paths.house_rules` | Path to the project's house rules Markdown file. |

Note: `pmo/inbox/`, `pmo/bin/pmo`, `pmo/.me` and `pmo/.gitignore` are fixed paths with no config key.

## `domain`

Optional project-domain metadata read by technical templates and permission validation.

| Key | Type | Description |
| --- | --- | --- |
| `domain.lifecycle_entity` | string or `null` | Single domain entity described by the `entity-lifecycle` document (for example `order`). |
| `domain.roles` | list of strings | Product permission role names as written in code (for example `[admin, editor, viewer]`). Validated against keys of `roles` in `permissions.yaml`. |

## `technical`

Optional settings read by technical document drafts (`draft-technical.md`).

| Key | Type | Description |
| --- | --- | --- |
| `technical.stacks` | list of strings | Stack names the codebase uses (see [`stacks.md`](stacks.md)). |
| `technical.consumers` | list of strings | Names of systems or teams consuming the API; generates one section each in `integration-guide`. |

## `subprojects`

Optional map of sub-project id (lowercase letters, digits and hyphens) to an object of optional text fields: `{ name, kind, stack, docs_dir, repo }`. `docs_dir` and `repo` must stay inside the project folder; when `repo` is a git repository, `snapshot.py` records its `HEAD` commit id under `git_heads`.

`tasks`, `issues` and `requirements` already have an optional `subproject` field bound to `subprojects`. To filter another register, add a `subproject` field to it and bind it with `enums: { subproject: subprojects }` (or `{ from: subprojects, extra: [shared] }`).

## `languages`

Configures the draft language and zero or more translation languages. Omitting `languages` selects English only. A strings file's `meta:` block supplies the language's settings (`label`, `dir`, optional `digits`, `separators`, `decimal`, `complete`): the shipped `skills/pmo-docs/assets/i18n/<code>.yaml`, then the project's `languages.<code>.strings` file, then keys in `languages.<code>`, each overriding the one before; for a shipped language such as `ar`, the `languages.ar` block may be omitted.

| Key | Type | Description |
| --- | --- | --- |
| `languages.draft` | string | Language code for original documents. Non-English generators, views and reports read the language's strings file. With none, `generate.py` exits `2`, and views and `overdue.py` are written in English with a note. |
| `languages.translations` | list of strings | Default translation language codes for doc types that do not override `translations`. |
| `languages.<code>.label` | string | Short display label (for example `EN`, `AR`). Defaults to `meta.label` when a strings file ships for `<code>`. |
| `languages.<code>.dir` | string | Text direction: `ltr` or `rtl`. Defaults to `meta.dir` when a strings file ships for `<code>`. |
| `languages.<code>.strings` | string (optional) | Project-relative path to a YAML strings file merged key by key over the shipped file (or supplying a language the skill does not ship). `enums:` translates vocabulary values for display only; registers keep English values. |
| `languages.<code>.decimal` | string (optional) | Single character used as the decimal mark when writing numbers (for example `","`); also counted in `separators` by `parity_check.py`. |
| `languages.<code>.glossary` | string (optional) | Project-relative path to the Markdown translation glossary (`## Approved`, `## Proposed`, optional `## Do not translate`). |
| `languages.<code>.names` | string (optional) | Project-relative path to the YAML names file (`approved:` and `proposed:` register wording). |
| `languages.<code>.digits` | string (optional) | Exactly 10 characters for digits `0` to `9` when the language does not use ASCII digits. |
| `languages.<code>.connectors` | map (optional) | `{ of, to, and }` connector words between numbers for parity checking. |
| `languages.<code>.separators` | string (optional) | Decimal or thousands separator characters used between digits. |

Quote language codes that YAML parses as booleans (`"no"`, `"on"`, `"off"`, `"yes"`).

Example:

```yaml
languages:
  draft: en
  translations: [ar]
  ar: { label: AR, dir: rtl, glossary: pmo/data/glossary-ar.md, names: pmo/data/names-ar.yaml }
```

## `vocab`

Map of vocabulary names to lists of allowed string values. An empty list (`[]`) accepts any value. `vocab.priority_order` defines task priority sort order, most urgent first. Full list of built-in vocabularies and defaults: [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml).

## `registers`

Map of register names to register definitions. Setting a register key to `null` removes that default register.

| Key under `registers.<name>` | Type | Description |
| --- | --- | --- |
| `file` | string | YAML filename inside `paths.registers`. |
| `view` | string | Generated Markdown filename inside `paths.views`. |
| `prefix` | string (optional) | Id prefix (for example `T`, `DEC`). Omitted on `roster` and `capacity`. |
| `fields` | list of strings | Exhaustive list of allowed entry fields; any unlisted field fails validation, except fields starting `x_`. |
| `enums` | map | Maps field names to a `vocab` list name, `subprojects`, `domain.roles`, or `{ from: <list>, extra: [...] }`. |
| `dates` | list of strings | Fields validated as `YYYY-MM-DD` (no time component). |
| `months` | list of strings | Fields validated as `YYYY-MM`. |
| `numbers` | list of strings | Fields that must be a number when set (an int or float, not a boolean). |
| `refs` | map | Maps field names to a target register name or list of register names (`null` disables the check). |
| `defaults` | map | Default field values filled in when omitted on an entry. |
| `closed` | list of strings | Status values treated as closed. |
| `pending` | list of strings | Status values treated as pending a decision (`decisions`, `changes`). |
| `gone` | list of strings | Status values treated as gone by `docs_audit.py` cross-reference checks. |
| `done`, `blocked`, `active` | list of strings | Task status groups used by generators, views and RAG calculation (`tasks` register). |
| `accepted` | list of strings | Change statuses counted as agreed scope changes (`changes` register). |

## `doc_types`

Map of doc type ids to document definitions. Rendered into `pmo/views/catalogue.md` by `render_views.py`. Setting a doc type to `null` removes it.

| Key under `doc_types.<type>` | Type | Description |
| --- | --- | --- |
| `title` | string | Display title and default `{title}` token value. Must not contain `/` or `\`. |
| `family` | string | Catalogue group: `Initiating`, `Planning`, `Executing`, `Monitoring and Controlling`, `Closing` (the PMI process groups) or `Product`; must be in `vocab.doc_family`. Shown as "not set" when missing; `docs_audit.py` flags it. |
| `template` | string | Template filename looked up in `paths.templates`, then the skill's `assets/templates/`. |
| `name` | string | Output filename pattern using `{title}`, `{period}`, `{date}`, `{subproject}`. Must not contain `/` or `\`. |
| `generated_from` | list of strings | Register names read by the document; changes to these registers mark finished documents stale. |
| `quoted_settings` | list of strings (optional) | Dotted config paths (for example `vocab.risk_level`, `project.currency`) quoted by the document; changes to their effective values mark finished documents stale and drafts behind. |
| `generator` | boolean or `null` | `true` enables pre-filling via `generate.py`; `false` or `null` disables it. |
| `entry` | string (optional) | Register name for one-per-entry generated types (`vendors`, `goals`, `changes`, `meetings`); `generate.py` then requires `--entry ID` from that register. |
| `per_subproject` | boolean | `true` creates one document per sub-project (requires `subprojects` and `{subproject}` in `name`). |
| `stale_days` | integer (optional) | Days after `last_updated` before `docs_audit.py` flags a finished document as old. |
| `max_heading_depth` | integer (`1`–`6`, optional) | Maximum heading level before `structure_check.py` warns. |
| `translate` | string | Translation timing: `in-period` (ask at Finish) or `after-close` (wait until period closes). |
| `translations` | list of strings (optional) | Overrides `languages.translations` for this doc type (`[]` disables translation). |
| `publish` | boolean | `false` excludes the doc type from `publish.py`. |
| `when` | string | Catalogue description of when to produce the document. |
| `regenerate` | string | Catalogue description of when to regenerate the document. |

## `publish`

Controls where `publish.py` (and `/pmo-docs:publish`) copies finished documents.

### Publish modes

| `publish.mode` | Effect |
| --- | --- |
| `none` | Nothing is published. |
| `folder` | Copies finished documents into a folder inside the project (`publish.path` must stay inside the project root). |
| `repo` | Copies finished documents into another local git repository (`publish.path` may be relative or absolute). `publish.py` only copies; the agent commits there only after a second confirmation and never pushes. |

### Publish keys

| Key | Type | Description |
| --- | --- | --- |
| `publish.mode` | string | `none`, `folder` or `repo`. |
| `publish.path` | string or `null` | Publish target folder. Required when `mode` is `folder` or `repo`. |
| `publish.url` | string or `null` | Optional web URL prefix; the dry-run listing prints the URL under each `new` document. |
| `publish.layout` | map (`type: subfolder`) | Maps a doc type id to a subfolder inside `publish.path`. Values may contain `{period}`, expanded from the document's front matter `period` (must be a safe folder segment; a missing or unsafe `period` exits `2`). Unlisted types go to the top level. |
| `publish.name_prefix_by_lang` | map (`code: prefix`) | Filename prefix added to published copies per language code (for example `en: "EN - "`). |

## `schedule`

Optional list of `{ recipe, when }` records documenting recurring recipe runs. `recipe` is a schedulable recipe name or project playbook; `when` is a human-readable time string. `release-notes`, `team-review`, `work-order` and `stage-plan` are not schedulable.

Example:

```yaml
schedule:
  - { recipe: weekly-status, when: "Mon 08:00" }
```

## Related

- How-to: [Override templates, playbooks and extend pmo-docs](../how-to/override-templates-and-extend-pmo.md), [Publish finished documents](../how-to/publish-documents.md), [Translate documents with a glossary](../how-to/translate-documents.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Sibling reference: [Registers reference](registers.md), [Document types reference](document-types.md), [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml), [`conventions.md`](../../skills/pmo-docs/references/conventions.md)
