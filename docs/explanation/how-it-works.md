# About how pmo-docs works

Why does `pmo-docs` separate project facts into one-line YAML registers, generate read-only views and check drafts with Python scripts instead of letting an AI coding agent write project documents directly?

**Scope:** This page explains the architecture of `pmo-docs` and the design decisions behind sparse configuration, whole-file overrides, hash-based staleness, the project launcher and house rules. It does not specify script flags or config keys, which live in the [scripts reference](../reference/scripts.md) and [configuration reference](../reference/configuration.md), nor does it give step-by-step procedures, which live in the [how-to guides](../how-to/draft-and-finish-a-document.md).

## Context

Language models are strong at turning structured facts into clear prose, and unreliable at remembering yesterday's status, keeping numbers consistent across sections, or honouring every formatting rule in a long document. Left on its own with free-form Markdown documents, an agent gradually invents dates, drops open risks, or drifts away from a project's structure.

`pmo-docs` splits that work along the line between deterministic bookkeeping and human-facing prose. Every project fact lives once in a plain YAML register inside the repository. Deterministic Python scripts validate those registers, render readable summaries, pre-fill data-heavy sections, and verify document structure and translation parity. The agent operates within those rails: it proposes register edits, writes narrative from verified facts, and leaves missing information visible under Open questions rather than guessing.

```mermaid
C4Context
  title System Context - pmo-docs
  Person(user, "Project user", "Owns project facts, reviews drafts and approves writes")
  System_Ext(agent, "AI coding agent", "Reads playbooks and project files, runs scripts and drafts prose")
  System(skill, "pmo-docs skill", "Shared playbooks, default templates, config defaults and Python scripts")
  System(pmo, "Project pmo/ folder", "Plain YAML registers, rendered views, documents, snapshots and overrides")
  System_Ext(target, "Publish target (optional)", "Local folder or separate git repository receiving finished copies")
  Rel(user, agent, "Requests tracking updates, drafts and approvals")
  Rel(agent, skill, "Reads playbooks and templates; runs check scripts")
  Rel(agent, pmo, "Updates registers and drafts; reads views")
  Rel(skill, pmo, "Validates registers, renders views and checks documents")
  Rel(skill, target, "Copies finished documents after confirmation", "publish.py")
```

Everything lives in plain files inside the project's git repository rather than a hosted tracker or database. That keeps project history next to the code, works offline, and lets teammates review changes through ordinary pull requests without running a server.

## Registers as truth, views as projections

In `pmo-docs`, registers are the only source of project facts: tasks, risks, issues, decisions, milestones, roster people and optional technical or governance registers. Each entry sits on a single line as a YAML flow mapping with a stable id (such as `T-014`). Keeping one entry per line makes git diffs readable and allows two writers on separate branches to add entries without colliding on multi-line formatting.

Views under `pmo/views/` are read-only Markdown tables rendered mechanically from those registers. Because views are sorted deterministically with no timestamps, committing them gives human readers clean tables on GitHub without creating noisy diffs, while any hand edit is immediately caught as a stale view. CSV and XLSX exports are views too: they carry no authority, and spreadsheet edits return only through intake with confirmation. Documents sit one layer above views: a document is a snapshot of register facts plus narrative for a point in time, and changing a fact means updating the register first and then refreshing the draft.

## Why checks are scripts rather than prompts

A prompt can ask a model to remember thirty heading rules, count matching rows, check every id against a vocabulary and verify that an Arabic translation keeps every number from its English original, yet models still slip when context grows long. Moving those rules into standalone Python scripts makes verification repeatable and independent of whichever model or agent harness is running.

Templates declare their own structural contract (`checks:` in front matter), and `structure_check.py` enforces it against the winning template rather than trusting the draft. Similarly, `render_views.py` enforces vocabularies, date formats, reference integrity and credential rejection, while `parity_check.py` verifies structural parity between a translation and its original. The agent can still fall back to reading files directly if scripts cannot run, but the workflow refuses to mark a document finished until deterministic checks confirm it.

## Settled design choices

Several structural choices shape day-to-day life with `pmo-docs`:

- **Sparse project configuration.** `pmo/config.yaml` stores `schema_version` and only the keys a project changes from the skill's defaults (with `null` removing a default map entry). Copying the full default config into every repository would freeze old keys in place so later skill improvements — new doc types, optional registers or tightened checks — would never reach existing projects.
- **Whole-file overrides with drift tracking.** Overriding a template, playbook or stack file means placing a full replacement file in `pmo/templates/` or `pmo/playbooks/` with `based_on: <name>@<version>`. Partial patches or section merges were avoided because they break silently when upstream templates change structure. Recording `based_on` lets `docs_audit.py` surface override drift explicitly so a team merges upstream updates on its own schedule. Strings files are the one exception and merge key by key: a flat map of translations has no document structure to break, and the unused-key check in `docs_audit.py` catches a reworded heading.
- **Hash-based staleness.** When a document is drafted or finished, `where.py --hashes` computes short hashes of the registers listed in `generated_from` and any config paths listed in `quoted_settings`, and stores them in front matter (`source_hashes` on originals, `source_hash` on translations). Comparing file hashes detects staleness accurately across machines, clones and uncommitted edits, whereas comparing file timestamps fails after every `git checkout` and comparing git commits fails whenever work is not yet committed.
- **No installed git hooks; a project launcher kept in the repository.** Skill installation paths vary across operating systems, agent harnesses and plugin updates, and `.git/hooks/` is never cloned with a repository. Instead of mutating a user's git hooks, `setup.py` writes a tiny POSIX shell launcher (`pmo/bin/pmo`) that resolves the installed skill dynamically across environment variables, project folders, the Claude plugin cache and user skill folders. Teams that want a pre-commit check or CI job call that single stable path.
- **House rules with a hard safety boundary.** `pmo/house-rules.md` lets a project adapt working conventions — naming conventions, domain terminology or custom recipes — without forking the skill. Those house rules override the skill's working rules, yet never override the Safety rules or the Definition of done. That boundary guarantees that a malicious or careless project file cannot weaken consent gates, enable unasked git pushes or silently close untested tasks.

## Connections

- **Safety and consent model ([About safety, consent and data](safety-and-data.md)):** The split between read-only checks and consent-gated writes directly reinforces the data-safety model: deterministic scripts keep data local, while explicit approval gates stop unreviewed changes from reaching registers, git history or external publish repositories.
- **Canonical vocabulary ([`GLOSSARY.md`](../../GLOSSARY.md)):** Distinguishing terms such as *stale* (a finished document or view whose register moved) from *behind* (a draft or translation that has not caught up) reflects the exact lifecycle boundaries enforced by `docs_audit.py` and `finish.py`.
- **Multi-writer git workflow ([Work with git and multiple writers](../how-to/work-with-git.md)):** One-line YAML entries, deterministic views, `renumber.py` and the `editor` warning field all stem from the decision to treat git as the only collaboration backend with no central server.

## Alternatives and trade-offs

- **Hosted issue trackers and wikis (Jira, Linear, Notion).** A hosted tool offers real-time concurrency, fine-grained permissions, search and native notifications without git merges. `pmo-docs` trades those away for plain files that live beside the code, work offline, survive tool lock-in and remain inspectable by any coding agent without API tokens or network calls.
- **Server-side locking versus advisory `editor` warnings.** Real locks prevent two teammates from editing the same draft simultaneously, at the cost of running infrastructure and managing stale locks. `pmo-docs` uses a lightweight front-matter `editor` slug that warns before overwriting, which works cleanly for small teams and requires human coordination when two writers work on the same document at once.
- **Strings-file localization versus per-language templates.** `generate.py` and `where.py --template` localize default templates through a flat YAML strings file (`assets/i18n/<code>.yaml`, optionally overridden key by key in the project), keeping one structural template per doc type across languages while letting register data stay in one language. Adding a new language requires translating its strings file (or marking it `complete: false` while partial) rather than duplicating every template.
- **Whole-file overrides versus composable patches.** Whole-file overrides keep templates readable and debuggable in one file, yet require manual reconciliation when a new skill release adds a section to a template a project overrode.

## Related

- Reference: [Project folder reference](../reference/project-folder.md), [Registers reference](../reference/registers.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About safety, consent and data](safety-and-data.md)
- How-to: [Draft and finish a document](../how-to/draft-and-finish-a-document.md), [Override templates, playbooks and extend pmo-docs](../how-to/override-templates-and-extend-pmo.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
