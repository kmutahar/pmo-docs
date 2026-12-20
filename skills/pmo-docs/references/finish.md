---
playbook_version: 2
---

Reads: the draft, for a translation its original, pmo/config.yaml (doc_types.<type>.generated_from and quoted_settings), `where.py` output, the registers named in `generated_from` (only to see when they last changed).

# Finish

Turn a draft the user has approved into a finished document. The Finish steps are defined in `SKILL.md`; this playbook decides when to run them.

## Steps

1. **Find the draft**
   Use the document the user named. If none is named, list the documents under `paths.documents` with `status: draft` and ask which. Finish only the ones named ("all" means every draft).
   A translation (`translation_of` in its front matter) is finished only after the parity check in `references/translate.md`. If the scripts cannot run, open the original and the translation, compare them by hand section by section (headings, table row counts, ids, dates, numbers), report each difference as "section: original X, translation Y", change nothing and leave it `status: draft`.
   A document that is already finished: say so and stop, unless `docs_audit.py` reports it stale, in which case offer a new draft (`references/draft.md`).

2. **Check the registers have not moved**
   Compare the `source_hashes` recorded in the draft with current hashes from `where.py --hashes`. If any differs, name the registers or settings that changed and ask: refresh the draft first, or finish anyway. Only if the draft has no `source_hashes` (written by hand), record the current ones and do not compare file dates. Never refresh over the user's edits.

3. **Look at the open questions**
   If the draft still has open questions, list them and ask whether to finish anyway. They stay in the document.

4. **Finish**
   Do the Finish steps in `SKILL.md`, in order, on the one document (the recorded hashes are replaced only after the answer in step 2). Steps 5 to 7 are one call, `finish.py <file>`. The last Finish step writes the snapshot (`pmo/snapshots/`).

5. **If a check fails**
   `finish.py` prints the errors and changes nothing. Fix what is mechanical (a placeholder, a heading's spelling). A failure that needs a decision or a fact goes back to the user. Do not set `status: finished` until `structure_check.py` reports no errors.

6. **Reply**
   Give the path, the result of the checks (warnings included), the registers whose hashes were recorded, the snapshot written, the translations made or skipped, and that the user commits it when they choose.

## Do not

- Publish, send or commit.
- Regenerate content the user wrote.
