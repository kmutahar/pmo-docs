# Update pmo-docs and bring pmo/ up to date

Use this guide when a new version of `pmo-docs` is released, or when a script reports `pmo/ is behind the skill`. Updating is a two-step process: update the installed skill first, then bring each project's `pmo/` folder up to date.

**Prerequisites:** An existing `pmo-docs` installation and a project with `pmo/config.yaml`. For fresh installation instructions, see [`README.md` — Installation](../../README.md#installation).

## 1. Update the installed skill

Update the skill using the same method you used to install it:

- **Claude Code (plugin install):** run in your terminal, then restart Claude Code:
  ```sh
  claude plugin marketplace update pmo-docs && claude plugin update pmo-docs@pmo-docs
  ```
- **Antigravity, Codex and other agents (`npx skills`):** run:
  ```sh
  npx skills update
  ```
  (Prefix with `DISABLE_TELEMETRY=1` if you opt out of `npx skills` telemetry.)
- **Manual / curl or agent-guided install:** re-run the release download commands from [`README.md` — Installation](../../README.md#installation) with the newer release tag, or paste the agent install prompt again so the agent compares the installed copy and asks before replacing it, then restart your agent.

Updating the skill changes only the shared skill copy on your machine — it does not modify any project's `pmo/` folder yet.

## 2. Preview what your project needs (`--update --dry-run`)

In your project root, check whether `pmo/` is behind the updated skill without modifying any files:

```sh
pmo/bin/pmo setup --update --dry-run
```

Or ask your agent to check and update `pmo/`. Review the printed plan, which lists any pending items in execution order:

1. Due `schema_version` migrations (`scripts/migrate/NNNN_*.py`).
2. Missing `pmo/inbox/` files (`.gitignore`, `.ignore`) and `.me` in `pmo/.gitignore` (never overwrites files you edited).
3. Replacing `pmo/bin/pmo` if the shipped launcher changed.
4. Re-quoting older unquoted open-text register entries (`register.py requote`).
5. Re-rendering views (`render_views.py`).
6. Updating `skill_version` in `pmo/config.yaml` last.

## 3. Apply the project update

> **Warning:** `setup --update` can run schema migrations and rewrite register quoting across `pmo/`. Ensure your working tree is clean (or committed in git) before applying so you can inspect the full diff and roll back cleanly with `git checkout` if needed.

Once you have reviewed the dry-run list, confirm with your agent or run:

```sh
pmo/bin/pmo setup --update
```

- If any step fails, `setup --update` stops immediately without advancing `skill_version`. Fix the reported problem and run `pmo/bin/pmo setup --update` again; completed steps are safe to repeat.
- If you only want to refresh the launcher without running a full update, run `pmo/bin/pmo setup --launcher` (ask before overwriting a modified launcher).
- Note: a plain writing run of `pmo/bin/pmo render_views` on a behind project only adds missing `pmo/inbox/` files and `.me` in `pmo/.gitignore`, and advances `skill_version` only when no migration, launcher update or requoting is pending.

If `render_views` then reports errors, see Troubleshooting. A register whose `fields` list you override in `pmo/config.yaml` does not get new built-in fields until you [add them](override-templates-and-extend-pmo.md#5-add-a-field-to-an-existing-register-or-add-a-new-register).

### Changes to check after updating to 1.10

- **Localized generators and templates:** `generate.py` and `where.py <type> --template` now write in the draft language when a strings file exists (for example `ar`). Projects that previously set `generator: null` and maintained hand-translated template overrides in `pmo/templates/` keep working unchanged; you may remove those `generator: null` lines and heading-only overrides to switch to the built-in generators.
- **`{period}` in `publish.layout`:** `publish.layout` subfolders may now include `{period}` (expanded from each document's front matter `period`). Layouts without `{period}` are unchanged; a finished document without `period` under a `{period}` layout is listed and exits `2` rather than publishing to a flat path.
- **`generate.py --check FILE` and `generated_with`:** newly generated documents record `generated_with` in front matter so `generate.py --check FILE` can verify generated sections against the registers without writing. Older generated documents without `generated_with` keep working; `--check` exits `2` on them and names the flags to pass when refreshing with `--stdout`.
- **Snapshot `git_head` and `subprojects.<id>.repo`:** `snapshot.py` now records `git_head` when the project is a git repository, and `git_heads` for any `subprojects.<id>.repo` folder inside the project that is a git repository. Projects outside git omit both keys.
- **`--entry` for one-per-entry generators (`doc_types.<type>.entry`):** `statement-of-work` (`VND-`), `product-description` (`GL-`), `change-request` (`CR-`) and `meeting-minutes` (`MTG-`) now take `--entry ID` and record it in `generated_with`.
- **New doc types and 18 new generators:** `go-live-plan` and `sprint-review` are built in (a custom doc type in `pmo/config.yaml` with either id now collides and merges over the built-in block; rename your type to keep it separate), and 18 existing register-backed doc types now ship with `generator: true`. A project override in `pmo/templates/` that omits a section a new generator fills exits `2` until you add the section or set `generator: null`.

### Changes to check after updating to 1.9

- **Sub-project values:** a `subproject` value on a task, issue or requirement now fails validation while `subprojects:` is empty in `pmo/config.yaml` (`render_views` names the entry). Declare the sub-project ids in the config, or clear the value.
- **Capacity plan template:** `capacity-plan` is at `template_version: 2` (adds `Estimated days` and `Load`, removes the `Flag` placeholder column in favour of `Overloaded or at risk`) and has a generator. Review a `pmo/templates/capacity-plan.md` override against the default (see [Override templates](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update)).
- **Test acceptance template:** `test-acceptance` is at `template_version: 2` and adds a `Priority` column to `Test cases`. A finished document on version 1 gets template-version and table-column warnings while it keeps the old columns, until you regenerate it.
- **Intake playbook:** `intake.md` is at `playbook_version: 2` (adds the `## Spreadsheets` workflow). Review a `pmo/playbooks/intake.md` override against the default.
- **Exports:** `paths.exports` is a new key (default `pmo/exports`); `export.py` creates the folder when it first writes there. Add it to `.gitignore` if you do not want exports committed.
- **Overridden `fields:`:** a register whose `fields` list you copied into `pmo/config.yaml` does not get the new fields until you add them: `tags` (every register with an id), `subproject` (`tasks`, `issues`, `requirements`), `estimate_days` (`tasks`), and `scenario`, `priority` and `related_tasks` (`tests`).

### Changes to check after updating to 1.8

- **New doc types:** `gate-review`, `exception-report` and `acceptance-certificate` are built in. A custom doc type in `pmo/config.yaml` with one of these ids now collides with the built-in type: its keys merge over the built-in ones and the built-in template and generator apply. Rename your type (and its template) to keep it separate.
- **Task dependencies:** `depends_on` on a task holds task ids only. An entry that points it at a `D-` id now fails validation (`render_views` reports `depends_on 'D-001' is not an id in tasks`). Move those ids to `dependency`.
- **Status report template:** `status-report` is at `template_version: 3` and gains a `## Trend` section. An older `pmo/templates/` override still generates; `generate.py` prints a note that the section is missing. Copy the section from the default template to get it, then raise `template_version` (see [Override templates](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update)).
- **New view:** `render_views` also writes `pmo/views/timeline.md`; `render_views` never overwrites a `timeline.md` it did not write and exits `1` naming it: move or rename that file.

## 4. Refresh Claude Code script permissions (Claude Code only)

Because Claude Code plugin updates install into a new versioned cache folder, existing rules in `.claude/settings.local.json` may still point to the previous skill folder and trigger repeated permission prompts.

1. Preview the updated scoped allow rules:
   ```sh
   pmo/bin/pmo setup --permissions
   ```
2. Apply them once confirmed:
   ```sh
   pmo/bin/pmo setup --permissions --yes
   ```

## 5. Check for override drift

If your project overrides any templates, playbooks or stack files under `pmo/templates/` or `pmo/playbooks/`, check whether any shipped defaults moved forward:

```sh
pmo/bin/pmo docs_audit
```

If **Override drift** reports findings, follow [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update).

## Verify the result

Confirm registers, views and `pmo/` version state are current:

```sh
pmo/bin/pmo setup --update --dry-run
pmo/bin/pmo render_views --check
```

Expect `setup --update --dry-run` to report nothing pending, `render_views --check` to print `registers valid, views current` (exit `0`), and `skill_version` in `pmo/config.yaml` to match the installed skill version.

## Troubleshooting

- **`render_views` reports that a budget field `must be a number`:** Budget amounts (`low`, `medium`, `high`, `approved`, `actual`, `committed`, `rate`) accept numbers only. Replace text such as `TBD` with a number, or leave the field empty.
- **Script exits `2` saying the project is newer than the skill:** A teammate updated `pmo/` with a newer `pmo-docs` release than the one installed on your machine. Update your local skill (step 1) and retry; do not edit `skill_version` or `schema_version` down by hand.
- **Schema `1` to `2` migration fails because both `priorities.yaml` and `goals.yaml` exist:** Merge or remove the redundant file in `pmo/registers/`, then re-run `pmo/bin/pmo setup --update`.
- **Claude Code still prompts for every script call after `--permissions --yes`:** Open the project folder interactively in Claude Code and ensure the workspace is trusted, then start a fresh session.

## Related

- Reference: [Scripts reference](../reference/scripts.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Next step: [Audit your documents and fix findings](audit-your-documents.md)
