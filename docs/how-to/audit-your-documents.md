# Audit your documents and fix findings

Use this guide when preparing for a monthly review, a release, or project closure to find stale finished documents, behind drafts or translations, drifted template/playbook overrides, broken links and dangling register references.

**Prerequisites:** An initialised `pmo/` folder with documents under `pmo/documents/`. For script exit codes, see the [scripts reference](../reference/scripts.md).

## 1. Run the mechanical audit

Run both read-only checks from the project root:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo docs_audit
```

- Exit `1` from `docs_audit` means findings were reported (not that the script crashed); read the Markdown report printed to stdout.
- To evaluate age limits (`stale_days`) against a specific date, pass `--as-of YYYY-MM-DD`.
- To check only what blocks closing a project (`project.stage: closed`) — such as open risks or issues missing `handed_to` — run:

```sh
pmo/bin/pmo docs_audit --closing
```

## 2. Draft a full audit report (including reading checks)

The scripts catch mechanical issues; reading checks catch drift between checklists and `tasks.yaml`, commits behind `code_ref`, and contradictions against source code. Ask your agent:

```text
docs-audit
```

- To also check code-derived documents against source code, name the code folder and documents folder in your request (otherwise code drift is listed under `Not checked`).
- To let the agent fix missing front-matter keys on drafts under `pmo/documents/`, ask for `docs-audit --fix` (note: `--fix` is a recipe option for the agent, not a flag on `docs_audit.py`). The agent shows all planned edits first and waits for your confirmation.

## 3. Resolve each finding by category

Work through the audit report's sections in order of impact:

- **Front matter / Structure:** Fix missing front-matter keys, headings or table columns. If a template heading was renamed, run `pmo/bin/pmo structure_check --suggest "<file>"` to see the rename hints. A document made from an older template version gets warnings, not errors, for sections it lacks: redraft it or add them.
- **Stale (finished document) or draft behind:** A register in `generated_from` or a setting in `quoted_settings` changed. Re-open or refresh the draft and Finish it again (see [Draft and finish a document](draft-and-finish-a-document.md)).
- **Old:** The finished document is older than `doc_types.<type>.stale_days`. Review whether its facts still hold, then set `status: draft`, refresh if needed, and Finish again to update `last_updated`.
- **Override drift:** A shipped template, playbook or stack file advanced past your override's `based_on` version. Compare your override against the skill's default, merge any needed changes, and raise `based_on` (see [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md)).
- **Missing translation, Translation behind or Parity:** Run the translation workflow to create or bring the translation back in step (see [Translate documents](translate-documents.md)).
- **Glossary / Names:** Fix duplicate or malformed glossary IDs (`G-001`), restore exact `## Approved` / `## Proposed` headings, or remove stale register/id/field keys from the names file.
- **Registers_xref:** An open entry references a `dropped`, `closed` or `superseded` entry (or a status in `registers.<name>.gone`). Update the reference or close the dependent entry, then run `pmo/bin/pmo render_views`.
- **Registry integrity:** Add the missing template/playbook referenced in `pmo/config.yaml`, or remove orphan files in `pmo/templates/` not bound to any doc type.
- **Broken links:** Repair relative links inside `pmo/documents/`.

> **Warning:** Never un-tick a finished checklist silently when it disagrees with `tasks.yaml`. Confirm with the owner whether the task should be marked `done` (with test evidence) or whether the checklist needs a refreshed draft.

## Verify the result

Re-run the mechanical checks until both report zero errors:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo docs_audit
```

Expect `registers valid, views current` (exit `0`) and `**Total findings: 0**` (exit `0`) from `docs_audit`.

## Troubleshooting

- **Weekly document flagged as missing or misplaced by `docs_audit`:** Older drafts that put a month (`2026-03`) in front-matter `period` instead of an ISO week (`2026-W10`) cannot be placed by the audit. Rewrite `period` to the ISO week label printed by `pmo/bin/pmo where <type> --week`.
- **Non-ASCII dash in an id causes reference errors:** Run `pmo/bin/pmo structure_check --dashes pmo/registers/*.yaml` to locate en-dash, em-dash or minus-sign characters inside register ids (without file arguments it checks documents only) and replace them with ASCII `-`.
- **Audit flags `pmo/` is behind the skill:** Run `pmo/bin/pmo setup --update --dry-run` and follow [Update pmo-docs and bring pmo/ up to date](update.md).

## Related

- Reference: [Scripts reference](../reference/scripts.md), [Configuration reference](../reference/configuration.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Next step: [Draft and finish a document](draft-and-finish-a-document.md), [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md)
