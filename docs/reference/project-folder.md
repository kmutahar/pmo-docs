# Project folder reference (`pmo/`)

This page specifies the files and folders `pmo-docs` creates inside a project, when each is created, and which files belong in git. Configurable folder paths are specified in [`configuration.md`](configuration.md#paths).

## Directory layout

```text
pmo/
├── bin/
│   └── pmo              # project launcher (mode 755)
├── config.yaml          # sparse project settings; defaults come from the skill
├── .gitignore           # ignores local pmo/.me
├── .me                  # local roster slug of the current user (created on first multi-person draft)
├── house-rules.md       # project-specific rules layered over the skill's working rules
├── inbox/               # drop folder for chat exports and raw notes
│   ├── .gitignore       # ignores dropped files (*, !.gitignore, !.ignore)
│   └── .ignore          # keeps dropped files visible to search tools (!*)
├── data/                # translation glossaries and names files (created when needed)
├── registers/           # one YAML file per register (core at setup; optional on first use)
├── views/               # generated Markdown views, catalogue.md and timeline.md (read-only)
├── documents/           # drafts and finished documents
│   └── .gitkeep
├── exports/             # CSV files and workbook.xlsx from export.py, with a .generated list (created on export)
├── snapshots/           # Finish snapshot JSON files (<YYYY-MM-DD>.json; created on Finish)
├── templates/           # whole-file template overrides (created when needed)
├── playbooks/           # whole-file playbook overrides and custom stacks/ (created when needed)
└── i18n/                # project strings files overriding or adding a language (created when needed)
```

Outside `pmo/`, approving `setup.py --permissions --yes` creates or updates `.claude/settings.local.json` and appends `.claude/settings.local.json` to the project's root `.gitignore`.

## Tracking and ownership

| Path | Created | Commit to git | Edit by hand |
| --- | --- | --- | --- |
| `pmo/bin/pmo` | At setup (`setup.py`) | Yes | No (`setup.py --launcher` or `--update` updates it) |
| `pmo/config.yaml` | At setup | Yes | Yes (except `skill_version`, written by scripts) |
| `pmo/.gitignore` | At setup | Yes | Yes (keep `.me` ignored) |
| `pmo/.me` | On first draft when roster has ≥2 people | No (ignored by `pmo/.gitignore`) | Yes (one roster slug) |
| `pmo/house-rules.md` | At setup | Yes | Yes |
| `pmo/inbox/.gitignore`, `pmo/inbox/.ignore` | At setup (or `setup.py --update`) | Yes | No |
| Files dropped in `pmo/inbox/` | Placed by user | No (ignored by `pmo/inbox/.gitignore`) | User files; read in place, never copied into registers |
| `pmo/registers/*.yaml` | Core at setup; optional on first use | Yes | Yes (one YAML flow mapping per line, then run `render_views.py`) |
| `pmo/views/*.md` | Rendered by `render_views.py` | Yes | No (regenerated deterministically from registers) |
| `pmo/documents/*.md` | Drafted by `generate.py` or agent | Yes | Yes (treated as hand-edited; never overwritten whole) |
| `pmo/exports/*` | Written by `export.py` | Yes | No (generated views; re-export instead, and bring edits back through intake) |
| `pmo/snapshots/*.json` | Written by `snapshot.py` on Finish | Yes | No |
| `pmo/data/*` | When configuring a translation language | Yes | Yes (users move glossary/names rows from Proposed to Approved) |
| `pmo/templates/*.md` | When overriding a template | Yes | Yes (keep `based_on: <type>@<version>`) |
| `pmo/playbooks/**/*.md` | When overriding a playbook or adding a stack | Yes | Yes (keep `based_on:` when overriding a shipped file) |
| `pmo/i18n/*.yaml` | When overriding or adding a language's strings (`scaffold.py --strings`) | Yes | Yes (merges key by key over any shipped strings file) |
| `.claude/settings.local.json` | Only on `setup.py --permissions --yes` | No (added to root `.gitignore`) | Yes (holds machine-specific skill paths) |

## Setup safety guarantees

- A first-time `setup.py` never overwrites an existing file; on an existing `pmo/.gitignore` it only appends `.me` if absent. `--launcher` and `--update` do replace `pmo/bin/pmo`, and `--update` rewrites registers, documents and template headings (preview with `--update --dry-run`).
- Running `setup.py` without `--update` on an existing project writes nothing and reports whether `pmo/` is behind the skill.
- `pmo/` holds roster names and project facts; if your repository is public, everything committed under `pmo/` is public.

## Related

- How-to: [Work with git and multiple writers](../how-to/work-with-git.md), [Update pmo-docs and bring pmo/ up to date](../how-to/update.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md), [About safety, consent and data](../explanation/safety-and-data.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Sibling reference: [Configuration reference](configuration.md), [Registers reference](registers.md), [`PRIVACY.md`](../../PRIVACY.md)
