---
playbook_version: 1
---

Reads: pmo/config.yaml (doc_types), pmo/house-rules.md, `where.py` output, the doc type's template, the registers named in its `generated_from`.

# Draft

Write one draft of one document from its template and the registers. Rules for filling a template are in `SKILL.md` (Documents, Working rules, Empty values).

## Steps

1. **Identify the document**
   First, when the roster has two or more people and `pmo/.me` is missing, ask "Which roster person are you?" and wait for the answer before anything else (`SKILL.md`, Documents, Editor). Never guess. Ask in text when the user said not to use interactive questions.
   A request to translate a document goes to `references/translate.md`. Take the doc type from `doc_types` in the config; ask if it is unclear. Take the period from the request. With none, use the current month (a weekly document, such as `weekly-plan`, uses the current week: pass `--week`). A type named by `{date}` needs the date of the event: ask. For an existing draft whose `editor` is someone else, see `SKILL.md` (Documents, Editor).

2. **Find the paths**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py <type> [period] [--week] [--as-of YYYY-MM-DD] [--title TEXT]`. Use --title only when a playbook gives one (`govern.md`, `plan.md`, a recipe); a Finish later needs the same title. Note the document path, the template path, `template_version` and `generated_from`.
   When `where.py` prints `subproject:` lines and the document is about one sub-project, use its stack file and docs folder; ask which sub-project when that is unclear.
   - Document exists and is a draft: do not overwrite. If its `editor` is someone else, follow the Editor rule in `SKILL.md` (Documents). Ask whether to continue editing it or to refresh its register-derived parts. A refresh keeps the hand-written text and shows what changed.
   - Document exists and is finished: say so. If the user wants a new draft, set it back to `status: draft`, keep its `source_hashes` (Finish rewrites them) and continue as for a draft.

3. **Check the registers**
   If scripts cannot run (`where.py`, `render_views.py`, `generate.py`, `structure_check.py`): do not stop. Read the registers (`pmo/registers/`) and the template file directly, compute counts and lists by hand from the entries, write the document, and say in the reply that the script checks were not run. Fill each column only from the register field it stands for: never borrow another field (`requested_by` is not an owner), and write an empty value when the entry has none.
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/render_views.py --check`. Stop on validation errors and report them. If only the views differ from the registers, say so, offer to render them, and carry on.

4. **Read the template**
   When `languages.draft` is not `en`, run `python3 ${CLAUDE_SKILL_DIR}/scripts/where.py <type> --template` and read its output (it localizes the default template, prints a project override as written, and adds `lang` and `dir`); otherwise read the template file `where.py` printed. If that command cannot run, take every heading, column name and empty-value word from the `strings:` of `${CLAUDE_SKILL_DIR}/assets/i18n/<code>.yaml` (or the project's strings file) exactly; do not translate them yourself. Read the whole template, including its comments and `checks:`. The comments say how to fill each section; the checks say what will be verified.

5. **Gather the content**
   - For documents written from code (`entity-lifecycle`, `api-reference`, `integration-guide`, `architecture-overview`, `user-guide`), follow `references/draft-technical.md` to gather content from the codebase and stack files.
   - Read the registers named in `generated_from`. A document is a view of them.
   - Run `python3 ${CLAUDE_SKILL_DIR}/scripts/overdue.py` when the template lists overdue work.
   - Use git history only as read-only evidence (`references/git.md`).
   - A fact in no source: ask, or write the draft language's words for `not set`, `not provided` or `not recorded` (from its strings file, `${CLAUDE_SKILL_DIR}/assets/i18n/<code>.yaml` or the project's; see `SKILL.md`, Empty values), and list it as an open question. If a register lacks something the template needs, offer to add it (`references/track.md`); never fill it from an older document.

6. **Fill the template**
   - The doc type has `generator: true`: run `python3 ${CLAUDE_SKILL_DIR}/scripts/generate.py <type> [period] [--week] [--as-of DATE]` and fill only what it left (prose placeholders, `{{comment}}`-style cells, the agent sections). Put its `note:` lines in Open questions. `generate.py` does not write `editor`: add the key yourself (`SKILL.md`, Documents, Editor).
   - The document already exists (`generate.py` exits 3 and writes nothing): run `python3 ${CLAUDE_SKILL_DIR}/scripts/generate.py --check "<file>"` to see which generated sections differ from the registers (reusing the document's `generated_with` flags). To refresh, run `generate.py` with `--stdout` and the flags in `generated_with` (or, on an older document without `generated_with`, `--week`, `--title`, `--task`, or for a `stage-plan`/`gate-review` its `--from`, `--to` and `--milestone`), show the user the differences from the existing file, and replace only the generated sections after a yes. Never delete the file to regenerate it (`SKILL.md` Safety rule 3).
   - The doc type has no generator: fill every section as the Documents rules in `SKILL.md` say.
   Keep the comments in place; Finish removes them.


7. **Write the file**
   Write the document to the path `where.py` printed, creating the folder if needed. A new draft gets `editor: <slug>` from `pmo/.me` in its front matter (`SKILL.md`, Documents, Editor). A draft of a type with `generated_from` or `quoted_settings` gets the `source_hashes:` line from `where.py <type> [period] --hashes` in its front matter (a generator writes it). A request to draft is consent to write that one file.

8. **Check**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/structure_check.py "<file>"`. The comments you kept are reported as a warning, not an error. Fix every error and run it again.
   Compare counts: every task, goal or entry the template promises appears once, and numbers in the prose equal the rows in the tables.

9. **Reply**
   Give the path, a summary of three to six lines, the open questions (at most five), and the next step: edit it, then say it is ready to finish.

## Do not

- Break a rule in `SKILL.md`: Working rules "Finish only when asked", "Never sign for a person", "Existing documents are hand-edited".
- Edit registers, unless the user gave new facts (then follow `references/track.md` first).
