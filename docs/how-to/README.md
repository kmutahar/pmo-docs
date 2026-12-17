# How-to guides

Step-by-step guides for practitioners with an initialised `pmo/` folder (the idea guide also covers creating one) who want to accomplish a specific project-office task safely and verify the outcome.

## Project lifecycle

Use these guides at the moments that shape a project, from the first idea to closure.

- [Take an idea to an approved project](start-from-an-idea.md): capture a brief, draft what the decision needs, record Go or No-Go and promote the project.
- [Handle a change request](handle-a-change-request.md): record, draft and decide a change to scope, priority, owner or date.
- [Run a meeting and record minutes](run-a-meeting.md): draft an agenda, then record decisions, actions and minutes from your notes.
- [Close a project](close-a-project.md): settle open items and draft the closure report, handover plan and lessons learned.

## Day-to-day tracking and documents

Use these guides for regular project tracking, drafting reports and technical docs, and keeping documents healthy.

- [Track tasks, risks and other register entries](track-tasks-and-risks.md): add, update and close entries under the definition of done, handle scope changes and check overdue work.
- [Track a budget and report on it](track-a-budget.md): set the currency, record approved and actual spend, and draft a budget report with a red, amber or green rating.
- [Check project health before a status meeting](check-project-health.md): get a one-screen summary, filter the registers and compare projects.
- [Draft release notes from git history](draft-release-notes.md): turn one period's commits into reviewed release notes.
- [Draft and finish a document](draft-and-finish-a-document.md): draft from templates and generators, refresh after register changes, Finish and write snapshots.
- [Draft technical documents from code](draft-technical-documents.md): draft API references, architecture overviews, integration guides, user guides and entity lifecycles with `path:line` citations.
- [Audit your documents and fix findings](audit-your-documents.md): run `docs-audit` and resolve stale, behind, drifted and broken findings.

## Collaboration, intake and git

Use these guides when working with teammates, collecting updates offline, importing facts from chats, or enforcing checks in git and CI.

- [Review open work with the team](review-open-work-with-the-team.md): generate per-person Markdown or CSV checklists with `team-review` and preview returned CSV answers with `--import`.
- [Take tasks and decisions from chat exports](take-tasks-from-chat-exports.md): extract reviewed entries from chat exports or spreadsheets in `pmo/inbox/` without committing raw messages or credentials, and export registers to CSV or XLSX.
- [Work with git and multiple writers](work-with-git.md): add pre-commit hooks and GitHub Actions CI, commit `pmo/` safely, resolve merge conflicts and fix duplicate ids with `renumber.py`.

## Languages, publishing, automation and maintenance

Use these guides to translate documents, publish finished copies, schedule recurring drafts, adapt `pmo/` to your project, or upgrade after a new release.

- [Translate documents with a glossary](translate-documents.md): configure languages, translate with Approved and Proposed glossaries, keep translations in step or draft in another language.
- [Add a language strings file](add-a-language.md): add or override a strings file (`meta:`, `strings:`, region files and the `complete:` flag) to draft or translate in another language.
- [Publish finished documents](publish-documents.md): preview and copy finished documents to a project folder (`folder` mode) or another local git repository (`repo` mode).
- [Schedule a recurring recipe](schedule-a-recipe.md): record recurring recipes in `pmo/config.yaml` and install draft-only cron or harness schedules safely.
- [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md): add house rules, override templates or playbooks, resolve override drift, add stack files, register fields and sub-projects.
- [Update pmo-docs and bring pmo/ up to date](update.md): update the installed skill, run `setup --update --dry-run` and refresh Claude Code script permissions.

## Where to go next

- [Tutorials](../tutorials/README.md): need a guided practice run on a fake project first?
- [Reference](../reference/README.md): look up exact scripts, config keys, register names and doc types.
- [Explanation](../explanation/README.md): understand the architecture and consent model behind these workflows.
