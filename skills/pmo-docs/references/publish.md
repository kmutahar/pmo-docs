---
playbook_version: 1
---

Reads: pmo/config.yaml (publish, doc_types), `publish.py` output, `docs_audit.py` output.

# Publish

Copies finished documents to the configured folder or git repository. With the plugin the user types `/pmo-docs:publish`; without it the steps below are the same, run through the launcher (see "Without the plugin").

## Without the plugin

Use `pmo/bin/pmo publish [--as-of YYYY-MM-DD]` wherever the steps say `python3 ${CLAUDE_SKILL_DIR}/scripts/publish.py`; the flags are the same, and the launcher form only changes the command. Explain each listing line in plain words (`new`, `unchanged`, `stale`, `conflict`, `stale, conflict`, `invalid`, plus `drafts:` and `excluded:`). Never run `--apply` without a yes to that listing in this conversation (step 3).

`publish.layout` and `publish.name_prefix_by_lang` (`references/conventions.md`) change where a copy lands in the target: the listing's `REL` stays the source path, and the copy goes to the type's subfolder (with `{period}` expanded from the document's front matter `period`, if used) with the language's prefix on the file name. A document without `period` or with an unsafe `period` under a `{period}` layout stops the run with exit 2 (shown in the dry run first). Both default to empty, so a copy keeps its source path.

## Steps

1. **Check configuration**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/publish.py` (no `--apply`).
   If the publish mode is `none`, explain the two modes (`folder` and `repo`) and the config lines needed in `pmo/config.yaml`, then stop.

2. **Review candidates**
   Show the listing grouped by state:
   - Each `invalid` line carries its error count; `publish.py --only invalid` lists just those files. For each `invalid`, run `python3 ${CLAUDE_SKILL_DIR}/scripts/structure_check.py <path>` and show the errors; it is not published until it passes.
   - For each `conflict`, show the diff of target vs source (read both files) and ask, per file, whether to overwrite.
   - For each `stale`, explain which registers changed since the document was finished (run `python3 ${CLAUDE_SKILL_DIR}/scripts/docs_audit.py`) and ask whether to publish anyway (`--include`) or redraft first.
   - A `stale, conflict` document needs both: show the diff, then `--include` and `--overwrite` if the user agrees.

3. **Confirm the copy**
   Show the final list of files to copy with the `target:` folder and wait for the user's explicit yes.

4. **Apply changes**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/publish.py --apply` with the agreed `--overwrite <REL>` and `--include <REL>` flags. Report what was copied and report the `uncopied:` lines as the left-over list.

5. **Folder mode**
   If `publish.mode` is `folder`, tell the user the files are in place and that they commit them when ready (`references/git.md`). Stop.

6. **Repo mode**
   If `publish.mode` is `repo`:
   Run `git -C <path> status --short` and show the output. If it lists staged entries outside the copied files, name them: they stay out of the commit.
   Ask: "Commit these N files in <path>? (no push)".
   Only on a clear yes:
   Stage each copied file individually: `git -C <path> add -- <each copied target path>` (one path per argument, never `-A` or `.`).
   Commit: `git -C <path> commit -m "docs: publish <N> documents (<period or date>)" -- <each copied target path>` (the path list keeps work the user staged earlier out of the commit).
   Never push; show the user the command to push when they choose.
   Mention any pre-existing changes in that repository and leave them untouched.

7. **Reply**
   Summarise what was copied, what was skipped and why, commit status, and links when `url` is configured. Include a short, copy-pasteable announcement message in each language published so the user can share it if they wish; never send or post it.

## Limits

The Safety rules in `${CLAUDE_SKILL_DIR}/SKILL.md` apply: rule 1 for the `repo`-mode commit, rule 3 for overwrites. Only finished documents are copied, the source documents are never changed, and `--apply` runs only after the user says yes to the dry-run listing, in this conversation.
