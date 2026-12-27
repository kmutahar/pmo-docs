# Privacy Policy

Last updated: 2026-12-27 (UTC)

pmo-docs is a project-office and documentation workflow packaged as an Agent Skill. It is a folder of instructions, templates and Python scripts. An AI agent that you run (for example Claude Code) reads the instructions and runs the scripts on your own machine. This page explains what that means for your data.

In short: pmo-docs has no server, no account, no analytics and no network access of its own. It does not collect, send, sell or share anything.

## 1. Who is responsible

pmo-docs is an open-source project maintained by kmutahar. The maintainer does not operate any service for it, so the maintainer never receives your data. The source code is public at <https://github.com/kmutahar/pmo-docs> and you can check every statement on this page against it.

## 2. What data pmo-docs works with

pmo-docs reads and writes only files on your machine:

- **Your `pmo/` folder:** the registers (tasks, risks, decisions, changes and similar), the generated views, `config.yaml` (which records the skill version that last updated the project), `pmo/.gitignore`, `pmo/inbox/` (a drop folder for your chat exports and notes, with a `.gitignore` that keeps its contents out of git, and an `.ignore` that lets search tools see them; the skill reads a file there only when you ask), `pmo/.me` (a local, untracked file holding one roster slug), the house rules file (`pmo/house-rules.md`), the launcher (`pmo/bin/pmo`), the project's `.claude/settings.local.json` and `.gitignore` (only when you approve `setup.py --permissions`: it adds allow rules for the skill's scripts and a read rule for the skill folder, keeps your other settings and ignores that file in git), translation glossaries and names files (`pmo/data/`), exports (`pmo/exports/`, CSV and XLSX copies of your registers, written when you run `export.py`; they hold the same text as the registers), snapshots (`pmo/snapshots/`, written when you finish a document: register hashes, the ids and statuses of tasks, risks, issues and actions, and optional `git_head` / `git_heads` commit ids when the project or configured `subprojects.<id>.repo` folders are git repositories, no text), template and playbook overrides (`pmo/templates/`, `pmo/playbooks/`) and the documents you create from the templates.
- **Vendor entries:** the optional `vendors` register holds vendor names, contract references, dates and values that you give it. It never holds contract copies or credentials.
- **Client questions:** the optional `questions` register holds the questions you ask your client and a short summary of each answer that you give it. It never holds message text or contact details.
- **Project documents you point it at:** for example when you ask the agent to audit or draft a document.
- **Chat exports and pasted messages:** when you ask the agent to take tasks or decisions from a chat export, a spreadsheet (`.csv`, `.tsv`, `.xlsx`) or a pasted message, it reads it once (a spreadsheet through the read-only `read_sheet.py`). It does not copy the export, the spreadsheet or the message into the project. It writes only the facts you confirm, never message text, phone numbers or email addresses.
- **Your project's source code:** when you ask the agent to draft a technical document (API reference, integration guide, architecture overview, user guide, entity lifecycle), it reads routes, data models, permission rules, configuration and test files to cite what they say. It records names (for example variable and setting names), never secret values. It runs read-only git on the project repository (`git rev-parse`, `git log`, `git status -sb`, `git diff --stat`, `git show --stat`, `git tag --list`) to note which commit the code was read at and whether it has moved since. It runs a project command (for example listing the routes of a framework, building, or starting the app) only after you say yes, and never edits the code; a build writes its own output folder, and a live listing calls the app on your machine.
- **Your project's git history:** for release notes, status evidence and the docs audit, the agent reads commit subjects, dates, author names and diff summaries with read-only `git log`, `git status -sb`, `git diff --stat`, `git show --stat` and `git tag --list`. Nothing is copied out of the history except facts you confirm, though drafts may quote commit SHAs and reworded commit subjects.
- **Its own files:** the skill's instructions, templates and default configuration.

These files can contain personal data that you or your team wrote, such as names, email addresses, roles, task owners or meeting notes. pmo-docs does not look for this data, copy it elsewhere (except when you publish, see section 7) or build profiles from it. It only processes it locally so the agent can fill in, check and render your documents.

pmo-docs does not read your browser data, contacts, calendar, mailbox or keychains. Beyond the files above, access is limited as follows:

- **Environment variables:** the Python scripts read only `PMO_DEBUG` (which only shows a full error trace).
- **Project-folder boundary:** the Python scripts refuse config and project paths that leave the project folder (absolute paths, `..`, symlinks out of the project and `.git`), with two exceptions: publishing in `repo` mode (writes finished documents into another local repository after confirmation; see section 7), and paths you pass on the command line (`team_review.py --import`, `read_sheet.py FILE`, which is pre-approved and reads a spreadsheet or CSV anywhere you point it unless run through `pmo/bin/pmo`, `structure_check.py`, `parity_check.py`, and `portfolio.py --projects`, which is not pre-approved, reads only the named project folders, never scans parent folders and writes nothing).
- **History from another repo or folder (`--repo`, `weekly-status.md`):** for release notes (`--repo`) or status reports across folders you name, the agent reads the git history of another local repository with read-only `git -C`, and asks before each such command.
- **Project launcher (`pmo/bin/pmo`):** reads only `PMO_DOCS_SKILL`, `HOME`, `CLAUDE_CONFIG_DIR` and `CODEX_HOME` to locate the installed skill across project skill folders, the Claude plugin cache and user skill folders (full lookup order in [`skills/pmo-docs/references/conventions.md`](skills/pmo-docs/references/conventions.md), Launcher), and reads nothing else.

## 3. What pmo-docs does not do

- **No network calls.** The scripts use only the Python standard library and a vendored copy of PyYAML; the only programs they start are read-only `git rev-parse` (publish and snapshot) and the skill's own migration scripts, through Python (`setup.py --update`). They do not open connections, download files, call APIs or send email. The only web addresses in the code are inside comments, documentation text and the XML namespace names `export.py` writes into XLSX files (never fetched). (When you ask an agent to install or update the skill via `docs/INSTALL_FOR_AGENTS.md`, the agent downloads the release archive from GitHub only after you say yes. If you choose to install using the third-party `npx skills` CLI, that CLI downloads from GitHub and has its own optional anonymous telemetry that you can disable with `DISABLE_TELEMETRY=1`. The optional GitHub Actions workflow in `references/git.md` checks out this skill from GitHub in your own CI when you add it.) The agent may read public framework documentation on the web when you ask it to write a stack file for a framework the skill does not ship; it reads only pages it first shows you and you say yes to, names them in the stack file (`Checked against:`), and sends nothing from your project.
- **No telemetry or analytics.** Nothing is counted, logged remotely or reported back.
- **No credentials.** It does not look for, store or forward passwords, tokens, API keys or SSH keys. It stops reading a file when a value looks like a credential and names the file, not the value; anything it has read still goes to your model provider.
- **No cookies or tracking.** There is no website or app, so there is nothing to track.
- **No connectors.** It declares no MCP servers and connects to no third-party service.
- **No selling or sharing.** Because the maintainer never receives your data, there is nothing to sell or share.

## 4. Retention and deletion

pmo-docs keeps nothing of its own. It has no database, cache service or log that leaves your machine. The files it writes live in your project, and you keep, move, version or delete them as you choose. To remove everything pmo-docs created, delete the `pmo/` folder (and any generated documents) and uninstall pmo-docs (or remove the installed skill folder). There is no remote copy to ask us to erase.

If your project is in a Git repository, your Git history keeps earlier versions of these files according to your own Git settings. That is under your control, not pmo-docs'.

## 5. Your AI agent and its provider

pmo-docs does not choose where your data goes. When you use it through an AI agent, that agent reads the files it is given and sends the relevant text to its model provider so it can respond. For Claude Code, that is Anthropic and is covered by Anthropic's own terms and privacy policy. Other agents are covered by their providers' policies. The skill directs the agent to read the files listed in section 2, and everything the agent reads goes to its provider. This is outside the control of pmo-docs.

Before you let an agent work on a project, consider what the files contain. Do not put secrets, credentials or data you are not allowed to share with your agent's provider into `pmo/` or into documents you ask it to process.

## 6. Children

pmo-docs is a project-office tool for working professionals. It is not directed at, and not intended for, people under 18. It does not knowingly collect information from anyone, including children.

## 7. Security

All processing happens on your machine under your user account, with the permissions your agent has. You keep control through your agent's permission prompts and the skill's rules: `SKILL.md` pre-approves the skill's own scripts (`setup.py`, `register.py`, `generate.py`, `finish.py`, `render_views.py`, `renumber.py`, `snapshot.py`, `export.py` and the read-only checks, including `health.py`, `query.py`, `read_sheet.py`, which reads a spreadsheet you name, and `glossary_terms.py`, which reads a draft and the glossary and writes nothing) so they run without prompting, limited by the skill's rules (dry run first, ask before writing beyond the request).

- **Script write boundary:** the scripts only write inside the project folder, with one exception: publish `repo` mode copies finished documents into another local repository after your confirmation. `scaffold.py` is not pre-approved and writes only inside the project when `--apply` is passed (never overwriting an existing file). `portfolio.py` is not pre-approved, reads only the project folders named after `--projects` and writes nothing. Inside `pmo/`, scripts may also delete stale generated views (`render_views.py`), rename a register file or remove an old view during migration (`migrate/0002`), append `.me` to `pmo/.gitignore` (`setup.py`), and, on a project that is behind the skill, add missing `pmo/inbox/` files, replace `pmo/bin/pmo` when it differs, requote the registers, run the migrations and set `skill_version` in `pmo/config.yaml` (`setup.py --update`, which the agent runs only after you say yes to its dry-run list; a writing `render_views.py` run on a project that is behind only adds the missing `pmo/inbox/` files and the `.me` line of `pmo/.gitignore`, and sets `skill_version` only when nothing else is pending). The scripts take `--project DIR`, which the agent passes only for the project folder or a folder you named.
- **Publishing and commits:** publishing copies finished documents only after you say yes to the dry-run listing the agent shows you (both with `/pmo-docs:publish` and without the plugin, in `folder` and `repo` modes). In `repo` mode, the scripts only copy; the agent commits the copied files there only after a second yes (which can run that repository's own git hooks) and never pushes. Outside `repo` publishing it commits only when you ask for a commit in the conversation, and pushes only when you ask for exactly that.
- **Agent-guided installation:** installation via [`docs/INSTALL_FOR_AGENTS.md`](docs/INSTALL_FOR_AGENTS.md) writes the skill folder to `~/.agents/skills` or a project skill folder, and replaces an existing copy there, only after your explicit confirmation.
- **Pre-approved command patterns:** the skill lists the command patterns the agent may run without asking (`allowed-tools` in [`skills/pmo-docs/SKILL.md`](skills/pmo-docs/SKILL.md)). The read-only git patterns there do not stop every option that writes a file, reads outside the repository or runs a configured diff driver; Safety rule 1 in [`skills/pmo-docs/SKILL.md`](skills/pmo-docs/SKILL.md) forbids passing them.
- **Scheduled runs:** an unattended scheduled run ([`skills/pmo-docs/references/schedule.md`](skills/pmo-docs/references/schedule.md)) may write any file in the project, not only `pmo/`, so schedule it only in a project you trust.

To report a security problem, see "Contact" below.

## 8. Your rights

Because the maintainer holds no data about you, there is nothing to access, correct or delete on a server. Your files stay yours, and you can read, change or delete them at any time. If a law that applies to you gives you additional rights over data, you exercise them against whoever holds the data (your own organisation, or your agent's provider), not against pmo-docs.

## 9. Changes to this policy

If pmo-docs ever adds a feature that sends data off your machine, this policy will change first and the change will be listed in the release notes (`CHANGELOG.md`). The date at the top shows when this page last changed, and the full history is in the Git log of this repository.

## 10. Contact

For privacy questions, open an issue at <https://github.com/kmutahar/pmo-docs/issues> (never post private data in a public issue). To report a security vulnerability privately, follow [`SECURITY.md`](SECURITY.md) (open the **Security** tab on the repository page and choose **Report a vulnerability**).
