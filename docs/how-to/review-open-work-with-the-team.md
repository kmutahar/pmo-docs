# Review open work with the team

Use this guide before a weekly sync or review round to collect status updates from every owner — either as a readable Markdown checklist or as a CSV spreadsheet they fill in and return for preview and batch import.

**Prerequisites:** Valid registers (`pmo/bin/pmo render_views --check` passes) and owners listed in `pmo/registers/roster.yaml`. For `team_review.py` options, see the [scripts reference](../reference/scripts.md).

## 1. Generate the per-person review checklist

Choose the format that fits how your team replies:

- **Markdown checklist (for chat or a live meeting):** ask your agent `"team-review"`, or run:
  ```sh
  pmo/bin/pmo team_review
  ```
- **CSV spreadsheet (for asynchronous offline review):** ask your agent `"team-review --csv"` and give a file path if you want it saved, or redirect from the terminal:
  ```sh
  pmo/bin/pmo team_review --csv > team-review.csv
  ```
- **Translated wording:** if your project configures a language names file (`languages.<code>.names`), add `--lang CODE` (for example `--lang ar`) so entry descriptions and questions use that language's wording where available.

The output groups every open task, risk, issue, action and requirement by owner (in roster order), lists `Proposed` translation glossary rows under the project manager, and places entries with no owner (or an owner missing from `roster.yaml`) under an unassigned heading.

> **Tip:** To include plain-language review prompts on registers that do not have a `question` field by default, add `question` to `registers.<name>.fields` in `pmo/config.yaml` (see [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md)).

## 2. Assign any unowned entries and share the checklist

1. If the output lists entries with no owner, assign them in the registers first (see [Track tasks, risks and other register entries](track-tasks-and-risks.md)).
2. Share each person's section or CSV manually — the agent never emails, messages or sends files on your behalf.
3. Ask reviewers filling in the CSV to keep the `register` and `id` columns intact, put `x`, `yes`, `true` or `1` in the `done` column for completed items, and add any free-text update in the `answer` column. To propose a new task, fill the blank `tasks,new` row at the bottom (or add another row with `register` set to `tasks` and `id` set to `new`) with a `title`, plus optional `person`, `due`, `description` and `answer` for `notes`.

## 3. Preview proposed changes from a returned CSV

Once a reviewer returns the filled-in CSV, preview what would change without modifying any register:

```sh
pmo/bin/pmo team_review --import returned-review.csv
```

Or ask your agent `"team-review --import returned-review.csv"`.

The preview groups rows into status changes (`current -> done` or the register's first `closed` status), free-text answers with no status change, proposed new tasks (`title`, matched roster slug or `not on roster`, optional `due` and `notes`), ids already at the proposed status, unknown ids, skipped rows (such as glossary rows, or a `tasks,new` row missing a `title` when other details are filled in) and blank rows (including an untouched blank `tasks,new` template row).

> **Warning:** Confirm test evidence for any task moving to `done` before applying the batch. The rule is the [definition of done](../../skills/pmo-docs/SKILL.md#definition-of-done).

## 4. Confirm and apply the updates

1. Review the preview table, including unknown ids and skipped rows.
2. Give your agent one plain yes/no for the batch (and note any rows to exclude or adjust).
3. The agent edits each confirmed entry line by line (setting status, `done_on`/`resolved`/`closed` dates, and recording free-text answers in `notes` or the field you name), adds each confirmed new task to `tasks` with the next ID, initial status and matched roster slug (or omits/asks if blank or not on the roster), and runs `render_views.py`.
4. If the project manager approved any `Proposed` glossary rows during the review, move those rows up to `## Approved` in the glossary file while keeping their `G-` IDs.

## Verify the result

Confirm all updated registers validate cleanly and views reflect the imported answers:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo team_review
```

Expect `registers valid, views current` (exit `0`), and confirm the closed entries no longer appear in the new `team_review` output.

## Troubleshooting

- **`team_review --import` skips rows or reports unknown ids:** Verify the reviewer did not edit or strip the `register` and `id` columns, and check whether the spreadsheet tool dropped leading zeros from ids (for example turning `T-004` into `T-4`).
- **A requirement marked `accepted` still appears in the checklist:** `requirements` only considers `verified` and `dropped` as closed by default (`config.default.yaml`), so `accepted` stays open for review until verified.
- **CSV opens with garbled non-ASCII characters in Excel:** Save and import as UTF-8.

## Related

- Reference: [Scripts reference](../reference/scripts.md), [Registers reference](../reference/registers.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Next step: [Track tasks, risks and other register entries](track-tasks-and-risks.md), [Draft and finish a document](draft-and-finish-a-document.md)
