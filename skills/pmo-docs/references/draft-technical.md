---
playbook_version: 1
---

Reads: pmo/config.yaml (domain, technical, doc_types), the stack file for each stack, the registers named in the doc type's generated_from, the code the user names or the repository.

# Draft a technical document

Draft a technical document from the codebase and registers. Applies to `entity-lifecycle`, `api-reference`, `integration-guide`, `architecture-overview` and `user-guide`. For every other doc type, see `references/draft.md`. Rules for filling a template are in `SKILL.md`.

## Steps

1. **Identify the document**
   Confirm the doc type and period (`references/draft.md` steps 1 and 2). Stop and ask when needed config is missing: `domain.lifecycle_entity` for `entity-lifecycle`, `technical.consumers` for `integration-guide` (ask for consumer names; offer to set in config only after a yes), or `domain.roles` for `user-guide` and `entity-lifecycle`.

2. **Pick the stack**
   Read `technical.stacks`. If empty, read `Detected by:` across the project's `<paths.playbooks>/stacks/` files and the skill's `${CLAUDE_SKILL_DIR}/references/stacks/` files, compare with the repository, and propose the match. Ask the user to confirm the stack ("The code looks like Express. Use `express`?") and write nothing until they answer. Ask it in the same message as any other first question (such as "Which roster person are you?", `references/draft.md` step 1), so one reply settles both. When the user said not to use interactive questions, ask in text. The skill ships these stacks, each at `${CLAUDE_SKILL_DIR}/references/stacks/<name>.md`: `android-kotlin`, `angular`, `aspnet-core`, `django`, `express`, `fastapi` (also covers Flask), `flutter`, `go`, `ios-swift`, `laravel`, `nestjs`, `nextjs`, `nuxt`, `rails`, `react-native`, `spring-boot`. A stack in this list needs no project stack file: open it by that path. If none matches, ask the user once. After a yes, draft `pmo/playbooks/stacks/<stack>.md` from the framework's public documentation (read only pages you first show the user, and only for this), show the drafted stack file to the user and write it only after they say yes, with a `Checked against:` line that names what you read (or `Checked against: not checked`) and the headings: `Routes, pages or screens`, `Data models`, `Permissions and auth`, `Config and environments`, `Tests`, `List the API live`. Offer to set `technical.stacks`. Open each project stack file `<paths.playbooks>/stacks/<stack>.md` if present, else the skill default `${CLAUDE_SKILL_DIR}/references/stacks/<stack>.md` (read it by that path). Read the whole file with the Read tool, also while the stack still waits for confirmation; a search for its `Detected by:` line is not enough.

3. **Inventory**
   Use the stack file "Look in" lines to find routes, pages, screens, models, auth rules, config and tests. Use Glob, grep and Read; run a project's own code-graph or index tool only if the user says yes. Keep a short summary table (kind, count, folders) for the reply; do not write it to a file.

4. **Read the code**
   Open each item at file and line, read it and note facts. Cite `path:line` in the document. Skip generated files, vendored code and lockfiles (rules: `SKILL.md`, Documents).

5. **Fan out**
   When the inventory exceeds ~15 files, split by folder into slices. Run sub-agents if available (at most three at once), returning lines `item | path:line | fact` without code or secrets. Give each sub-agent the code-read rules of `SKILL.md` (Documents). Otherwise work through slices in order. Merge findings; conflicting facts go to Open questions.

6. **Record findings**
   Show facts that belong in registers (new roles not in `domain.roles`, environments, permissions, requirements) as proposals first; after a yes write them with `origin: proposed` (`references/track.md`). Record role and variable names (`SKILL.md`, Documents). Note a secret by file and line only (`SKILL.md`, No credentials).

7. **Fill the template**
   Follow `references/draft.md` steps 4 and 6. Set `code_ref` to the output of `git rev-parse HEAD` (read-only; `not set` without git). Every item carries `path:line`, except in a user guide (`SKILL.md`, Documents). Unseen details become `not recorded` in Open questions. Without user-provided output write "read from the code, not run".

8. **Live listing**
   Show the stack file's "List the API live" command and ask whether to run it. The user runs it, or says yes to the agent running it (`SKILL.md`, Documents). If output is provided, compare against code readings and list differences.

9. **Check and reply**
   Run structure check (`references/draft.md` step 8). Reply with the document path, inventory counts per kind, items not found, register proposals awaiting approval, and next steps.

## Do not

- Break the code-read rules in `SKILL.md`, Documents.
- Edit the code.
- Finish the document.
