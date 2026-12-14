---
playbook_version: 1
---

Reads: pmo/config.yaml (if present).

# Setup

Set up a project's `pmo/` folder and starter registers.

## Steps

1. **Check for existing setup**
   Check if `pmo/config.yaml` exists. If it exists, do not overwrite anything.
   Compare its `schema_version` with the skill's current version (`references/conventions.md`, Schema version and migrations):
   - Equal: the project is current on this point.
   - Older: a migration is due (`setup.py` lists the scripts).
   - Newer: the skill is out of date; update the skill (`setup.py` exits 2).
   Also compare `skill_version` with the skill's version (`SKILL.md` Working rules, Keep `pmo/` up to date). When the project is behind, follow `SKILL.md`, Working rules, Keep `pmo/` up to date. `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --update --dry-run` writes nothing; `setup.py --update` runs due migrations (in the order `setup.py` holds; `0001` is passed its `--yes`), adds missing `pmo/inbox/` files and `pmo/.gitignore` entries (never overwriting an edited file), replaces the launcher when it differs, requotes old register quoting, renders the views, and sets `skill_version` last. It stops at the first failure without setting `skill_version`; fix it and run it again.
   If only a launcher refresh was requested, go to step 3 with `--launcher`. Otherwise stop after reporting the status.

2. **Gather configuration and confirm**
   Ask the user for initial project details: project name, project manager, priority order, week start and stage. Show every choice with its options and mark the default, so the user does not have to know what exists. Never only say what will be used. List them in one message, for example:
   - Project name: free text (default: the folder name)
   - Project manager: free text, or `unknown` to leave it blank (then run `setup.py` without `--manager`, and say in the reply that the manager is an open question)
   - Priority order, most urgent first, any comma-separated levels: `high, medium, low` (default); or for example `critical, high, medium, low` or `p0, p1, p2, p3`
   - Week start: `monday` (default), `tuesday`, `wednesday`, `thursday`, `friday`, `saturday` or `sunday`
   - Stage: `active` (default), `pre-project` (idea not yet approved; no manager or team needed), `closing` or `closed`

   Reply "defaults" to keep the defaults. Ask for any missing name in its own question that takes free text, before the consent question, so the consent question is a plain yes or no. Unknown answers stay null and become open questions. For an idea that is not yet approved, use `--stage pre-project`: do not ask for a manager or team. Display the tree of files to be created and wait for one yes before running `setup.py` or writing any file (`SKILL.md`, Safety rule 3: ask before writing beyond the request):
   ```
   pmo/
   ├── bin/
   │   └── pmo
   ├── config.yaml
   ├── .gitignore         ignores .me
   ├── inbox/             drop chat exports and notes here; git never tracks them
   │   ├── .gitignore     keeps what you drop here out of git
   │   └── .ignore        shows those files to search tools and agents
   ├── house-rules.md
   ├── documents/
   │   └── .gitkeep
   ├── views/             one rendered .md per register
   └── registers/
       ├── actions.yaml       ├── assumptions.yaml   ├── budget.yaml
       ├── capacity.yaml      ├── changes.yaml       ├── decisions.yaml
       ├── dependencies.yaml  ├── goals.yaml         ├── issues.yaml
       ├── meetings.yaml      ├── milestones.yaml    ├── objectives.yaml
       ├── risks.yaml         ├── roster.yaml        ├── tasks.yaml
       └── teams.yaml
   ```
   Setup copies the project launcher `pmo/bin/pmo` (mode 755). On an existing project, `setup.py --launcher` writes only the launcher and replaces one that differs from the skill's: ask first when the project already has one (`SKILL.md`, Safety rule 3). Optional registers (`requirements`, `tests`, `environments`, `permissions`, `facts`, `lessons`, `benefits`, `stakeholders`, `raci`, `vendors`, `questions`) are not created at setup; they are copied on their first entry (`references/track.md`).

3. **Run setup script**
   Execute `scripts/setup.py` with the chosen flags:
   `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py [--name TEXT] [--manager TEXT] [--priority-order LIST] [--week-start DAY] [--stage STAGE] [--launcher] [--update [--dry-run]]`
   Pass `--week-start` when it is not Monday, and `--stage` when it is not `active`. Pass `--launcher` on an existing project to write or replace only `pmo/bin/pmo`, and `--update` to bring it up to date (step 1).

   **Script approvals (Claude Code).** The skill's pre-approval of its scripts lasts only for the turn that loads it; later messages prompt for every script call. After setup, offer to fix that: run `python3 ${CLAUDE_SKILL_DIR}/scripts/setup.py --permissions` (writes nothing), show the user the file (`.claude/settings.local.json` in this project, never the global settings or the shared `settings.json`: the rules hold this machine's skill path, so they must not be committed) and the rules it prints, and ask one yes/no. Only on a yes given in this conversation run it again with `--yes`; never run `--yes` on your own, for a skill update or on any other file. It adds only `Bash(python3 <skill folder>/scripts/<name>.py *)` rules for the skill's own scripts and a `Read` rule for the skill folder, and keeps everything else in the file. It also adds `.claude/settings.local.json` to the project's `.gitignore` (created if missing). Offer it again after a skill update, because the rules name the skill's folder. Offer it also when `.claude/settings.local.json` is missing (a fresh clone, or the file was deleted: it is git-ignored, so each person needs their own) or when two script calls in a row needed the user's approval. Once per session; a no ends the offers for that session. Claude Code applies project rules only after the user has trusted the folder; if prompts continue, say so.

   `pmo/playbooks` and `pmo/templates` exist only when the project overrides a default: do not look for them, and create them only for an override.

4. **Verify and next steps**
   Run `python3 ${CLAUDE_SKILL_DIR}/scripts/render_views.py --check` to confirm registers and views are valid.
   Advise next steps:
   - Add your first tasks in `pmo/registers/tasks.yaml`.
   - Or draft the project charter.
   If the project has a git remote, note in one line that `pmo/` holds people's names.
