<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/logo/stacked-on-dark.svg">
    <img src="branding/logo/stacked-color.svg" alt="pmo-docs" width="220">
  </picture>
</h1>

<div align="center">

[![Release](https://img.shields.io/github/v/release/kmutahar/pmo-docs)](https://github.com/kmutahar/pmo-docs/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/kmutahar/pmo-docs/ci.yml?branch=main&label=ci)](https://github.com/kmutahar/pmo-docs/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/kmutahar/pmo-docs)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform: Linux, macOS](https://img.shields.io/badge/platform-linux%20%7C%20macOS-lightgrey)
![Agent Skill](https://img.shields.io/badge/agent%20skill-claude%20code%20%7C%20codex%20%7C%20agy-informational)
[![Website](https://img.shields.io/badge/website-pmo--docs.mutahar.me-86206F)](https://pmo-docs.mutahar.me)

</div>

An Agent Skill that keeps a project's tasks, risks and decisions in plain YAML files and drafts project documents from them, so the agent does not invent facts. Website: [pmo-docs.mutahar.me](https://pmo-docs.mutahar.me). Release history is in [`CHANGELOG.md`](CHANGELOG.md).

**Start here:** [install](#installation) (2 commands for Claude Code) → [quick start](#quick-start) (3 steps) → [see it on a fake project](docs/tutorials/walkthrough.md).

**Jump to:** [Documentation](#documentation) · [How it works](docs/explanation/how-it-works.md) · [How-to guides](docs/how-to/README.md) · [Reference](docs/reference/README.md) · [Working with git](docs/how-to/work-with-git.md) · [Safety](#safety) · [Limits](docs/reference/stability-and-limits.md) · [Contributing](#contributing)

## Overview

You keep registers (tasks, risks, issues, decisions and more) as one-line YAML entries in your project. Scripts validate them and render read-only views. When you ask your coding agent for a weekly status, a project plan or release notes, it drafts from those registers and a template, and a script checks the draft before you finish it.

Example requests:

| You say | What happens |
| --- | --- |
| `weekly-status` | Drafts a status report from current tasks, risks and milestones. |
| `add a task: set up staging, high priority, due 2026-03-10` | Logs the task and updates the views. |
| `team-review` | Prints a review checklist per person of the open entries they own; add `--csv` for one row per entry, `--import FILE.csv` to preview the changes from a filled-in CSV. |
| `draft the budget report` | Compares approved, actual and committed amounts and rates the forecast red, amber or green. |
| `draft release notes` | Turns recent tasks, changes and git history into a release-notes draft. |
| `translate the status report into Arabic` | Writes `<name>.ar.md` next to the original and checks that structure, ids and numbers match. |

Terms such as register, view, draft and Finish are defined in [`GLOSSARY.md`](GLOSSARY.md).

## Prerequisites

- Python 3.10 or newer on Linux or macOS (Windows through WSL).
- An agent that reads Agent Skills (see the table under Installation).

Nothing to `pip install`: PyYAML is bundled with the skill, and the skill works alone.

## Installation

### Claude Code

Run these slash commands inside a Claude Code session (this installs the skill plus `/pmo-docs:init` and `/pmo-docs:publish`):

```text
/plugin marketplace add kmutahar/pmo-docs
/plugin install pmo-docs@pmo-docs
```

This installs a copy of the skill folder only. The short form clones over SSH when an SSH key is set up for GitHub, and over HTTPS otherwise. To force HTTPS, use the web address:

```text
/plugin marketplace add https://github.com/kmutahar/pmo-docs.git
```

### Antigravity, Codex and other agents

These agents read skills from `~/.agents/skills`. With Node.js, install with one command:

```sh
npx skills add kmutahar/pmo-docs -g
```

Omit `-g` to install for one project only. `npx skills` is a third-party CLI with anonymous install telemetry on by default; prefix with `DISABLE_TELEMETRY=1` to opt out (`pmo-docs` itself makes no network calls).

Without Node.js, copy the skill folder from the release tag:

```sh
mkdir -p ~/.agents/skills
tmp=$(mktemp -d)
curl -fsSL https://github.com/kmutahar/pmo-docs/archive/refs/tags/v1.10.0.tar.gz | tar -xz -C "$tmp" \
  && [ -f "$tmp/pmo-docs-1.10.0/skills/pmo-docs/SKILL.md" ] \
  && rm -rf ~/.agents/skills/pmo-docs \
  && cp -R "$tmp"/pmo-docs-1.10.0/skills/pmo-docs ~/.agents/skills/pmo-docs
rm -rf "$tmp"
ls ~/.agents/skills/pmo-docs/SKILL.md ~/.agents/skills/pmo-docs/scripts
```

Restart the agent or open a new session and ask it to list its skills. `pmo-docs` should appear. For one project only, copy the folder to `.agents/skills/pmo-docs` in that project. You can also download `pmo-docs-<version>.zip` from the [GitHub release](https://github.com/kmutahar/pmo-docs/releases) and unzip it into `~/.agents/skills/`.

| Agent | Status |
| --- | --- |
| Claude Code | verified |
| Antigravity (`agy`) | verified |
| Codex | tested; works from `~/.agents/skills` |
| Gemini CLI, Cursor, Copilot | untested |

### Let an agent install it

Paste this into any coding agent. It reads [`docs/INSTALL_FOR_AGENTS.md`](docs/INSTALL_FOR_AGENTS.md), looks for existing copies, shows its plan, asks before every write, then installs and verifies.

```text
Read the raw text of https://raw.githubusercontent.com/kmutahar/pmo-docs/v1.10.0/docs/INSTALL_FOR_AGENTS.md (curl it, do not work from a summary), then follow it exactly to install and verify the pmo-docs skill for the agent you are running in. Respond in the user's language.
```

To upgrade an existing installation and bring `pmo/` up to date, see [Update pmo-docs and bring `pmo/` up to date](docs/how-to/update.md).

## Quick start

Run the agent in your project's root folder.

1. Ask: "set up a project office". The agent asks its questions, shows the files it will create and waits for your yes. You should see a `pmo/` folder (full layout in the [project folder reference](docs/reference/project-folder.md)).
2. Add people and first tasks. Ask the agent ("add a task: set up staging, high priority, due 2026-03-10"), or edit the files yourself, one entry per line. `owner` is a roster slug.

   ```yaml
   # pmo/registers/roster.yaml
   roster:
     - {slug: sam, name: Sam Example, role: Project manager}

   # pmo/registers/tasks.yaml
   tasks:
     - {id: T-001, title: "Set up staging server", priority: high, owner: sam, status: in-progress, due: 2026-03-10}
   ```

3. Render the views. Ask the agent, or run `pmo/bin/pmo render_views`. It validates the registers and writes the views and catalogue under `pmo/views/`. You should see `registers valid; wrote ... views`.

Then ask for a document: "draft the project charter" or "weekly-status". A worked example on a small fake project is in [`docs/tutorials/walkthrough.md`](docs/tutorials/walkthrough.md).

### Without an agent

Set `SKILL` to the skill folder (`skills/pmo-docs/` in a clone of this repo) and work in your project's root:

```sh
SKILL=/path/to/skills/pmo-docs
python3 "$SKILL/scripts/setup.py" --name "My project" --manager "Your Name"
# edit pmo/registers/tasks.yaml and pmo/registers/roster.yaml
python3 "$SKILL/scripts/render_views.py"
python3 "$SKILL/scripts/render_views.py" --check
```

`--check` writes nothing and exits 1 when the registers are invalid or a view is stale. Every script answers `--help`.

## Documentation

Browse the full documentation index at [`docs/README.md`](docs/README.md), or jump straight to what you need:

- **[Tutorials](docs/tutorials/README.md):** hands-on walkthrough on the fake Acme project to see registers, views, audits and translations in action.
- **[How-to guides](docs/how-to/README.md):** step-by-step guides for starting and closing projects, change requests, meetings, release notes, health checks, tracking entries, drafting and finishing documents, auditing, translating, publishing, scheduling, git workflows, chat intake, overrides and updates.
- **[Reference](docs/reference/README.md):** neutral lookup tables for scripts, the launcher, commands, recipes, `pmo/config.yaml`, registers, doc types, stacks, the `pmo/` tree and `1.x` stability.
- **[Explanation](docs/explanation/README.md):** background on how `pmo-docs` works, why checks live in scripts, and how safety and consent boundaries operate.

## Safety

`pmo-docs` reads your `pmo/` folder and files you point it at (everything the agent reads goes to its model provider), writes under `pmo/` after confirmation for anything beyond the request, makes no network calls from its scripts, never stores credentials, and never pushes to git unless you ask for exactly that.

The first skill call in a fresh project asks for a Skill-tool permission; allow it so checks stay active (headless `claude -p` runs require the project folder to be opened and trusted interactively once).

For the full consent model and data boundaries, see [About safety, consent and data](docs/explanation/safety-and-data.md), [`PRIVACY.md`](PRIVACY.md), [`SKILL.md`](skills/pmo-docs/SKILL.md) (Safety rules) and [`SECURITY.md`](SECURITY.md).

## Contributing

Pull requests are welcome — open them against `dev` (PRs targeting `main` are retargeted to `dev`; `main` moves on release). Check an issue's status before starting: `Backlog` is open to pick up, `In progress` has an open PR, and `In review` is already built on `dev` waiting for the next release. Reference the issue in your PR description with `Closes #N` or `Implements #N` so its status can be tracked. Only a closing keyword such as `Closes #N` in a commit message closes the issue at release; `Implements #N` does not.

Run the tests with `python3 -m unittest discover tests`. To run the evals on your own agent or judge, see [Evals on another agent or judge](dev/maintaining.md#evals-on-another-agent-or-judge). CI runs the tests and a privacy scrub on every pull request and every push to `dev` or `main`. The local commit gate (`.githooks/`) needs a list of names that only the maintainer has, so contributors leave it off and rely on CI. Repository layout, rules for working on this repo and the maintainer's procedures (evals, security scan, releases) are in [`AGENTS.md`](AGENTS.md) and [`dev/maintaining.md`](dev/maintaining.md).

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for the full text. Also: [privacy policy](PRIVACY.md) and [terms](TERMS.md).
