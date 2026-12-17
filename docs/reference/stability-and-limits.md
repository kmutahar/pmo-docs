# Stability and limits reference

This page specifies the `1.x` compatibility contract, schema versioning rules, platform requirements and known functional limits of `pmo-docs`. Release history is owned by [`CHANGELOG.md`](../../CHANGELOG.md); full data and security boundaries are owned by [`PRIVACY.md`](../../PRIVACY.md).

## Compatibility promise (`1.x`)

- **Config and register stability:** from `1.0` onward, `pmo/config.yaml` (`schema_version: 2`) and `pmo/registers/*.yaml` are backward compatible across all `1.x` releases.
- **Additive changes:** new config keys, register fields, optional registers, doc types and scripts introduced in `1.x` are optional. Existing `1.x` projects continue to validate and render without edits. The exception: since `1.4.0`, budget amounts must be numbers, so text such as "TBD" in an estimate is an error.
- **Breaking changes:** any change that invalidates an existing project's config, register format or required template structure waits for the next major version, increments `schema_version`, ships with numbered migration scripts under `skills/pmo-docs/scripts/migrate/`, and includes an upgrade note in [`CHANGELOG.md`](../../CHANGELOG.md).
- **Forward-version guard:** a `schema_version` newer than the installed skill supports makes scripts write nothing and exit `2`. A newer `skill_version` is refused only by `setup.py` and a writing `render_views.py` run.

## Runtime requirements and dependencies

- **Python:** `3.10` or newer. Every script exits with an explicit version error below `3.10`.
- **Operating systems:** Linux and macOS (Windows through WSL).
- **Dependencies:** Python standard library plus vendored pure-Python PyYAML (`safe_load` only) in `skills/pmo-docs/scripts/_vendor/`. No third-party packages require installation.
- **Encoding:** all files are read and written as UTF-8 (BOM stripped and CRLF normalised on read).
- **Network:** scripts make zero network calls and start no programs other than read-only `git rev-parse` (`publish.py`, `snapshot.py`, and `where.py --delta` and `generate.py` through it) and the skill's own migration scripts through Python (`setup.py --update`).

## Known limits

- **Concurrency and multi-writer editing:** `pmo-docs` uses plain files in git without a server or locking service.
  - Register entries are one line each to minimise merge conflicts; duplicate ids after a merge fail validation and are resolved with `renumber.py`.
  - Views are deterministic (sorted, no timestamps); resolve view conflicts by re-running `render_views.py`.
  - The front-matter `editor` field on a draft triggers a warning prompt before another person edits it; it is not a hard lock.
- **Generators and languages:** `generate.py` writes in `languages.draft` when a strings file exists (shipped under `assets/i18n/` or configured via `languages.<code>.strings`), and exits `2` when a non-English draft language has no strings file. Register text stays as written; translations are written by the agent using headings, columns and labels from `where.py --template --lang <code>`.
- **Translation parity scope:** `parity_check.py` compares structural equivalence (heading levels and order, table dimensions, ids, numbers, list items and ticked boxes). It does not judge prose quality or semantic accuracy.
- **Document formats:** templates and output documents are plain Markdown only. `pmo-docs` does not export documents to Word, PDF or spreadsheets; `export.py` writes the registers (not documents) as CSV or XLSX.
- **Headless agent sessions (`claude -p`):** project-level allow rules in `.claude/settings.local.json` (written by `setup.py --permissions`) are ignored by headless runs until the project folder has been opened and trusted interactively in Claude Code once.
- **Unattended scheduled runs:** scheduled recipes draft only and never finish, publish or commit, but run with the agent's write access to the project folder. Schedule only in repositories you trust.
- **Public repository visibility:** `pmo/registers/roster.yaml` and documents contain names, roles and project facts. Anything committed under `pmo/` is visible to anyone with access to the repository.

## Related

- How-to: [Update pmo-docs and bring pmo/ up to date](../how-to/update.md), [Work with git and multiple writers](../how-to/work-with-git.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md), [About safety, consent and data](../explanation/safety-and-data.md)
- Sibling reference: [Scripts reference](scripts.md), [Configuration reference](configuration.md), [`PRIVACY.md`](../../PRIVACY.md), [`CHANGELOG.md`](../../CHANGELOG.md)
