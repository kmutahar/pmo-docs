# How to translate documents with a glossary

Use this guide to configure a translation language, translate a document with a controlled glossary and names file, bring a behind translation back in step after the original changes, or draft original documents directly in another language.

**Prerequisites:** An initialised `pmo/` folder and at least one original document under `pmo/documents/`. For all `languages` and `doc_types.<type>.translate` config keys, see the [configuration reference](../reference/configuration.md#languages).

## 1. Configure the translation language

Add a `languages` block to `pmo/config.yaml` (quoting any code YAML reads as a boolean, such as `"no"` or `"on"`):

```yaml
languages:
  draft: en
  translations: [ar]
  ar:
    label: AR
    dir: rtl
    glossary: pmo/data/glossary-ar.md
    names: pmo/data/names-ar.yaml
```

- **Optional script-matching keys:** if your language uses non-ASCII digits, different decimal/thousands separators, or connector words between numbers (`3 of 5`), add `digits`, `separators` and `connectors` under `languages.<code>` so `parity_check.py` matches numbers accurately.
- **Per-doc-type overrides:** set `doc_types.<type>.translations: []` to skip translating a type, or `doc_types.<type>.translate: after-close` to wait until the period closes before prompting at Finish.
- Validate the new config:
  ```sh
  pmo/bin/pmo render_views --check
  ```

## 2. Translate a document

Ask your agent to translate a specific document (the agent never translates unasked):

```text
translate the 2026-03 status report into Arabic
```

What the agent does:

1. Runs `where.py <type> [period] --lang <code> --hashes` to resolve `<name>.<lang>.md`, `translation_of`, `dir`, `glossary`, `names` and the original's `source_hash`.
2. Applies every row under `## Approved` in your glossary and keeps every bullet under `## Do not translate` untouched in the draft language.
3. Appends any new domain terms under `## Proposed` with the next unused `G-NNN` ID (and new translated register names/titles under `proposed:` in the names file) without editing `## Approved` or `approved:`.
4. Preserves identical heading levels and order, table shapes, backticked ids, dates (`YYYY-MM-DD`), numbers, list items and checkboxes.
5. Runs `parity_check.py` and `structure_check.py` on the new translation draft.

## 3. Approve proposed terms and finish the translation

1. Open your glossary (`pmo/data/glossary-<code>.md`) and move reviewed rows from `## Proposed` up to `## Approved`, keeping each row's `G-NNN` ID unchanged. Do the same from `proposed:` to `approved:` in your names file (`pmo/data/names-<code>.yaml`) if used.
2. Review the translation wording.

> **Warning:** Never change project facts, numbers, dates or statuses directly inside a translation. If a reviewer flags a factual error, update the register and original document first, then bring the translation back in step.

3. Finish the original document first (a translation cannot be finished while its original is still a draft), then ask your agent to finish the translation:
   ```text
   finish the Arabic 2026-03 status report
   ```

## 4. Bring a behind translation back in step

When the original changes after a translation was made, `docs_audit` lists the translation under `Translation behind`. Ask your agent:

```text
bring the Arabic 2026-03 status report back in step
```

The agent runs `parity_check.py`, compares the changed sections side by side, shows you the list of sections to update, and edits only those sections after your confirmation — preserving hand-edited phrasing in untouched sections.

## 5. Draft original documents in a non-English language (optional)

If your project writes originals in a language other than English:

1. Set `languages.draft: <code>` and define `languages.<code>` (including `separators` if different from English).
2. Set `generator: null` on the 13 generator doc types in `pmo/config.yaml`, because `generate.py` writes English only and exits `2` otherwise (see the [document types reference](../reference/document-types.md#generators-13)).
3. Copy each template you use from `skills/pmo-docs/assets/templates/` into `pmo/templates/`, translate its headings and table columns, and add `based_on: <type>@<version>` so `structure_check.py` matches your language's headings.

## Verify the result

Run parity, structure and audit checks across your translations:

```sh
pmo/bin/pmo parity_check
pmo/bin/pmo structure_check
pmo/bin/pmo docs_audit
```

Expect `0 file(s) differ from their originals` from `parity_check`, `0 file(s) with structure errors` from `structure_check`, and zero findings under `Translation behind`, `Parity`, `Glossary` and `Names` in `docs_audit`.

## Troubleshooting

- **`where.py --lang` exits `2` (`has no translations configured`):** Either add the code to `languages.translations`, or override `doc_types.<type>.translations` if the doc type defaults to `[]` (such as `overdue-report` or `docs-audit-report`).
- **`parity_check` reports number mismatches in RTL or non-ASCII digits:** Add `digits`, `separators` and `connectors` to `languages.<code>` in `pmo/config.yaml` and re-run `parity_check`.
- **`docs_audit` reports a glossary ID or heading error:** Ensure the glossary has exact `## Approved` and `## Proposed` headings (plus optional `## Do not translate`) and unique `G-001`-style IDs that are never reused when moving rows.

## Related

- Reference: [Configuration reference](../reference/configuration.md), [Scripts reference](../reference/scripts.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Next step: [How to publish finished documents](publish-documents.md)
