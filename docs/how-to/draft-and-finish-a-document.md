# Draft and finish a document

Use this guide to create a new document draft from your registers, refresh it if registers move during review, and Finish it once approved. It produces a validated, finished document with recorded register hashes and a snapshot for future delta tracking.

**Prerequisites:** Valid registers (`pmo/bin/pmo render_views --check` passes). For the full list of doc types and which ones use `generate.py`, see the [document types reference](../reference/document-types.md).

## 1. Identify the doc type and period

Check which doc type fits your need in `pmo/views/catalogue.md` (or ask the agent `"which documents are due?"`). Decide the target period:

- **Weekly documents** (`status-report` weekly, `weekly-plan`): specify the week or say `"weekly-status"`.
- **Monthly documents** (`status-report` monthly, `project-plan`, `team-checklist`, `capacity-plan`, `budget-report`): specify `YYYY-MM` or use the current month.
- **Event-dated documents** (`change-request`, `meeting-agenda`, `meeting-minutes`, `client-questions`, `exception-report`, `docs-audit-report`): specify the event date (`--as-of YYYY-MM-DD`). `change-request` and `meeting-minutes` also need the register entry they cover (`--entry ID`).
- **One-off documents** (`project-charter`, `decision-log`, `roadmap`, `scope-wbs`, `quality-plan`): no period needed.

If your roster has two or more people and `pmo/.me` does not exist yet, tell the agent which roster person you are when asked so new drafts record your `editor` slug.

## 2. Draft the document

Ask your agent to draft the document or run a named recipe:

```text
weekly-status
draft the project charter
draft the 2026-03 delivery report
draft the 2026-03 budget report
draft the quality plan
```

- For [generator doc types](../reference/document-types.md#generators) (`status-report`, `project-plan`, `decision-log` and others), the agent runs `generate.py` to pre-fill tables and counts from the registers, then fills only the remaining prose sections and open questions.
- To preview or generate from the terminal without an agent:

```sh
pmo/bin/pmo where status-report 2026-03 --hashes
pmo/bin/pmo generate status-report 2026-03
```

- If you are drafting a document read from source code (`api-reference`, `architecture-overview`, `integration-guide`, `user-guide`, `entity-lifecycle`), use [Draft technical documents from code](draft-technical-documents.md) instead.
- If the agent cannot run scripts in your environment, it reads the registers and template directly and marks the document as a draft without hashes; do not Finish a document until the scripts can run and verify it.

Review the generated draft under `pmo/documents/`, fill in any items listed under `## Open questions` (updating the underlying registers first if a project fact changed), and leave template HTML comments in place until Finish.

## 3. Refresh a draft after register changes

If registers changed while the draft was open, check what moved since the last Finish snapshot:

```sh
pmo/bin/pmo where --delta
```

Then ask your agent to refresh the draft (for example, `"refresh the 2026-03 status report"`).

> **Warning:** Never delete an existing draft to regenerate it. Deleting loses hand-written narrative and review edits.

- For generator doc types, `generate.py` refuses to overwrite an existing file (exit `3`); the agent runs `generate.py --stdout`, shows you the diff, and replaces only the generated sections after you confirm.
- If another teammate is listed as `editor` in the draft's front matter, confirm when the agent asks before taking over edits.

## 4. Finish the document

Finish turns an approved draft into a finished document (`status: finished`), strips template comments and `checks:`, validates structure, records `source_hashes`, and writes a snapshot under `pmo/snapshots/`.

> **Warning:** Resolve or explicitly accept every item in `## Open questions` before finishing. Once finished, editing the document returns it to `status: draft`.

Ask your agent:

```text
finish the 2026-03 status report
```

Or run the script steps from the terminal:

1. Confirm registers and views are clean:
   ```sh
   pmo/bin/pmo render_views --check
   ```
2. Print the current `template_version` and `source_hashes:` line and copy them into the draft front matter (`finish.py` does not add them):
   ```sh
   pmo/bin/pmo where status-report 2026-03 --hashes
   ```
3. Run `finish.py` on the draft file (add `--as-of YYYY-MM-DD` when working at a pinned date):
   ```sh
   pmo/bin/pmo finish "pmo/documents/2026-03 - Status report.md"
   ```
4. Write the Finish snapshot so future `where.py --delta` runs compare against this point:
   ```sh
   pmo/bin/pmo snapshot
   ```

If your project configures translations for this doc type with `translate: in-period`, the agent asks once whether to translate and finish each configured language now (see [Translate documents](translate-documents.md)).

## Verify the result

Confirm the finished document passes structure checks and reports zero findings in the audit:

```sh
pmo/bin/pmo structure_check "pmo/documents/2026-03 - Status report.md"
pmo/bin/pmo docs_audit
```

Expect `0 file(s) with structure errors` from `structure_check`, `status: finished` and a populated `source_hashes` line in the document's front matter, a new `<YYYY-MM-DD>.json` file in `pmo/snapshots/`, and no stale/structure errors for the document in `docs_audit`.

## Troubleshooting

- **`finish.py` fails and leaves the file unchanged:** Read the printed structure errors (leftover `{{placeholder}}`, missing or misordered `##` heading, altered table columns, or a failed template check), fix them in the draft, and re-run `finish.py`.
- **`source_hashes` differ at Finish time:** Decide whether to refresh the draft with the newer register state first, or explicitly confirm finishing with the snapshot as drafted.
- **Template headings changed since an older draft was written:** A document with a lower `template_version` than its template only warns about the missing sections and the checks that name them; update it to the newest template. Run `pmo/bin/pmo structure_check --suggest "<file>"` to see which headings were renamed or added, update the headings while keeping your prose, and re-run `structure_check`.
- **Finished document later shows as stale in `docs_audit`:** A register in `generated_from` or a setting in `quoted_settings` changed after Finish. Re-open the document as a draft (`status: draft`), refresh the changed sections, and Finish again.

## Related

- Reference: [Document types reference](../reference/document-types.md), [Scripts reference](../reference/scripts.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Next step: [Translate documents with a glossary](translate-documents.md), [Publish finished documents](publish-documents.md)
