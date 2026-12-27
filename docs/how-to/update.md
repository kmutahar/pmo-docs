# Update pmo-docs and bring pmo/ up to date

Use this guide when a new version of `pmo-docs` is released, or when a script reports `pmo/ is behind the skill`. Updating is a two-step process: update the installed skill first, then bring each project's `pmo/` folder up to date.

**Prerequisites:** An existing `pmo-docs` installation and a project with `pmo/config.yaml`. For fresh installation instructions, see [`README.md` — Installation](../../README.md#installation).

## 1. Update the installed skill

Update the skill using the same method you used to install it:

- **Claude Code (plugin install):** run in your terminal, then restart Claude Code (or run `/plugin marketplace update pmo-docs`, update under `/plugin` > Installed, and run `/reload-plugins`):
  ```sh
  claude plugin marketplace update pmo-docs && claude plugin update pmo-docs@pmo-docs
  ```
- **Skills CLI (`npx skills`):** run (use `-p` instead of `-g` for project installs; prefix with `DISABLE_TELEMETRY=1` to opt out of `npx skills` telemetry):
  ```sh
  npx skills update pmo-docs -g -y
  ```
- **Gemini CLI (`gemini skills`):** re-run the install command (overwrites the existing copy with the latest version on `main`; add `--scope workspace` for workspace installs):
  ```sh
  gemini skills install https://github.com/kmutahar/pmo-docs.git --path skills/pmo-docs
  ```
- **Codex (`$skill-installer`):** remove `${CODEX_HOME:-~/.codex}/skills/pmo-docs` first (`$skill-installer` stops if the target folder exists), then run `$skill-installer https://github.com/kmutahar/pmo-docs/tree/main/skills/pmo-docs` and restart Codex.
- **Manual / curl or agent-guided install:** re-run the release download commands from [`README.md` — Installation](../../README.md#installation) with the newer release tag into the folder where `pmo-docs` is installed (for example `~/.gemini/config/skills/pmo-docs` or `~/.agents/skills/pmo-docs`), or paste the agent install prompt again so the agent compares the installed copy and asks before replacing it, then restart your agent (or run `/skills reload` in Antigravity or Gemini CLI).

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

> **Note:** Re-quoting changes register files without changing any fact, so finished documents built from those registers then show as stale in `docs_audit` and `publish`. Check that the register diff is only quoting before you decide whether to [finish them again](draft-and-finish-a-document.md#4-finish-the-document) (set `status: draft` first).

Once you have reviewed the dry-run list, confirm with your agent or run:

```sh
pmo/bin/pmo setup --update
```

- If any step fails, `setup --update` stops immediately without advancing `skill_version`. Fix the reported problem and run `pmo/bin/pmo setup --update` again; completed steps are safe to repeat.
- If you only want to refresh the launcher without running a full update, run `pmo/bin/pmo setup --launcher` (ask before overwriting a modified launcher).
- Note: a plain writing run of `pmo/bin/pmo render_views` on a behind project only adds missing `pmo/inbox/` files and `.me` in `pmo/.gitignore`, and advances `skill_version` only when no migration, launcher update or requoting is pending.

If `render_views` then reports errors, see [Troubleshooting](#troubleshooting). A register whose `fields` list you override in `pmo/config.yaml` does not get new built-in fields until you [add them](override-templates-and-extend-pmo.md#5-add-a-field-to-an-existing-register-or-add-a-new-register).

Then check [what to change for each version](#what-to-change-for-each-version) you are updating past.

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

## What to change for each version

Read every version newer than the one you updated from.

### 1.11

Check these:

- **You override a changed playbook in `pmo/playbooks/`:** compare it with the default, now `playbook_version: 2`, for `conventions.md`, `discover.md`, `draft.md`, `draft-technical.md`, `finish.md`, `plan.md`, `release-notes.md`, `team-review.md` and `translate.md`. See [Override templates](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update).
- **You override `scope-wbs` or `release-notes` (or have older documents):** `scope-wbs` is now `template_version: 3` (adds `## Scope changes`, and `generated_from` adds `changes`) and `release-notes` is now `template_version: 2` (adds `## Corrections`). Older documents warn until updated.
- **You override a management-plan template:** `risk-management-plan`, `schedule-management-plan`, `cost-management-plan`, `communications-management-plan` and `change-management-plan` now have `generator: true`. If your override omits a section the generator fills, generation exits `2` until you add the section or set `generator: null`.
- **You override `requirements` `fields:`:** add the new optional fields `applies_to` and `related` (linked to `requirements`).

Nothing to do:

- `team_review.py` adds a `## New tasks` hint in Markdown and a blank `tasks,new` template row in `--csv`; `--import` previews proposed new tasks before writing.
- `glossary_terms.py` adds read-only `--check`, `--next-id` and `--group` modes (no `FILE`), skips roster slugs/names and common filler words, and keeps non-Arabic combining marks inside words.
- `docs_audit.py` warns when a document file name does not match its doc type's `name` pattern.

### 1.10

Check these:

- **You publish with `{period}` in `publish.layout`** (new, optional): every finished document routed there needs `period` in its front matter. One without it is listed and `publish` exits `2`; it is not published to a flat path.
- **Your config has a custom doc type named `go-live-plan` or `sprint-review`:** rename it. Both are now built in, and your block merges over the built-in one.
- **You override a template in `pmo/templates/`:** 18 more doc types now have `generator: true`. If your override omits a section the generator fills, generation exits `2` until you add the section or set `generator: null`.
- **You run `generate.py` for `statement-of-work`, `product-description`, `change-request` or `meeting-minutes`:** pass `--entry ID` (`VND-`, `GL-`, `CR-` and `MTG-` ids). It is recorded in `generated_with`.

Nothing to do:

- `generate.py` and `where.py <type> --template` write in the draft language when a strings file exists (for example `ar`). Hand-translated overrides with `generator: null` keep working; you may remove those lines and heading-only overrides to use the built-in generators.
- New documents record `generated_with`, so `generate.py --check FILE` can compare generated sections with the registers without writing. On an older document, `--check` exits `2` and names the flags to pass when refreshing with `--stdout`.
- `snapshot.py` records `git_head`, and `git_heads` for each `subprojects.<id>.repo` folder inside the project that is a git repository. Outside git, both are omitted.

### 1.9

Check these:

- **A task, issue or requirement has a `subproject` value but `subprojects:` is empty:** validation now fails and `render_views` names the entry. Declare the ids in `pmo/config.yaml`, or clear the value.
- **You override `capacity-plan`:** compare it with the default, now `template_version: 2` (adds `Estimated days` and `Load`, replaces `Flag` with `Overloaded or at risk`). The type also has a generator now. See [Override templates](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update).
- **You have a finished `test-acceptance` document on version 1:** it gets template-version and table-column warnings until you regenerate it. Version 2 adds a `Priority` column to `Test cases`.
- **You override the `intake.md` playbook:** compare it with the default, now `playbook_version: 2` (adds `## Spreadsheets`).
- **You override a register's `fields:`:** add the new ones: `tags` (every register with an id), `subproject` (`tasks`, `issues`, `requirements`), `estimate_days` (`tasks`), and `scenario`, `priority` and `related_tasks` (`tests`).

Nothing to do:

- `paths.exports` is a new key (default `pmo/exports`), created on the first export. Add it to `.gitignore` if you do not want exports committed.

### 1.8

Check these:

- **Your config has a custom doc type named `gate-review`, `exception-report` or `acceptance-certificate`:** rename it and its template. These are now built in: your keys merge over the built-in ones, and the built-in template and generator apply.
- **A task's `depends_on` holds a `D-` id:** move it to `dependency`. `depends_on` takes task ids only (`render_views` reports `depends_on 'D-001' is not an id in tasks`).
- **You override `status-report`:** copy the `## Trend` section from the default, then raise `template_version` to `3`. Until then it still generates, and `generate.py` notes the missing section. See [Override templates](override-templates-and-extend-pmo.md#4-resolve-override-drift-after-a-skill-update).
- **You have your own `pmo/views/timeline.md`:** move or rename it. `render_views` now writes that file, never overwrites one it did not write, and exits `1` naming it.

### 1.7

Check these:

- **Your config defines a custom doc type named like a new built-in (for example `stage-plan`):** rename it or check its merged keys. Upgrading adds the built-in `generator` or `quoted_settings` keys to the merged config.

## Related

- Reference: [Scripts reference](../reference/scripts.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Next step: [Audit your documents and fix findings](audit-your-documents.md)
