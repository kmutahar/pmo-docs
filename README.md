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

Install across supported agents with [Skills CLI](https://github.com/vercel-labs/skills) (requires Node.js / `npx`), or open your agent's section below for native and manual install options that do not require Node.js.

```sh
npx skills add kmutahar/pmo-docs -g
```

Omit `-g` to install for one project only. `npx skills` is a third-party CLI with anonymous install telemetry on by default; prefix with `DISABLE_TELEMETRY=1` to opt out (`pmo-docs` itself makes no network calls).

To install for a specific agent (native installer, `npx`, or manual release copy), open its section:

<details>
<summary><b>Claude Code</b></summary>

Install as a plugin from inside a Claude Code session (adds the skill plus `/pmo-docs:init` and `/pmo-docs:publish`):

```text
/plugin marketplace add kmutahar/pmo-docs
/plugin install pmo-docs@pmo-docs
```

Or from your terminal (add `--scope project` to install for the current repository only):

```sh
claude plugin marketplace add kmutahar/pmo-docs
claude plugin install pmo-docs@pmo-docs
```

This installs a copy of the skill folder only. The short form clones over SSH when an SSH key is set up for GitHub, and over HTTPS otherwise. To force HTTPS, replace `kmutahar/pmo-docs` with `https://github.com/kmutahar/pmo-docs.git`.

Or install the skill only (without `/pmo-docs:init` and `/pmo-docs:publish`) via `npx skills`:

```sh
npx skills add kmutahar/pmo-docs -a claude-code -g
```

Or manually copy `skills/pmo-docs/` from the release archive below into `~/.claude/skills/pmo-docs` (global) or `.claude/skills/pmo-docs` (project).

</details>

<details>
<summary><b>Antigravity (<code>agy</code>)</b></summary>

Install via `npx skills`:

```sh
# Antigravity App, CLI, and IDE (~/.gemini/config/skills/pmo-docs)
npx skills add kmutahar/pmo-docs -a antigravity -g

# Antigravity CLI and App via shared cross-agent path (~/.agents/skills/pmo-docs)
npx skills add kmutahar/pmo-docs -a antigravity-cli -g
```

Without Node.js, copy `skills/pmo-docs/` from the release archive below into `~/.gemini/config/skills/pmo-docs` (global — shared across Antigravity App, CLI, and IDE; takes precedence over `~/.agents/skills/`), `~/.agents/skills/pmo-docs` (App and CLI), or `.agents/skills/pmo-docs` (workspace).

In an active `agy` CLI session, run `/skills reload`, then `/skills` to confirm `pmo-docs` loaded.

</details>

<details>
<summary><b>Codex</b></summary>

Use Codex's built-in `$skill-installer` inside a session (installs from `main` into `$CODEX_HOME/skills/pmo-docs`, default `~/.codex/skills/pmo-docs`):

```text
$skill-installer https://github.com/kmutahar/pmo-docs/tree/main/skills/pmo-docs
```

Restart Codex if the newly installed skill does not appear automatically.

Or install via `npx skills` (installs to `~/.agents/skills/pmo-docs`):

```sh
npx skills add kmutahar/pmo-docs -a codex -g
```

Or manually copy `skills/pmo-docs/` from the release archive below into `~/.agents/skills/pmo-docs` (global) or `.agents/skills/pmo-docs` (project).

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Install directly with Gemini CLI's built-in `gemini skills` (pulls `main` into `~/.gemini/skills/pmo-docs`; pass `--scope workspace` for `.gemini/skills/pmo-docs`):

```sh
gemini skills install https://github.com/kmutahar/pmo-docs.git --path skills/pmo-docs
```

Verify with `gemini skills list` or `/skills reload` in an active session.

Or install via `npx skills` (installs to `~/.agents/skills/pmo-docs`, which takes precedence over `~/.gemini/skills/`):

```sh
npx skills add kmutahar/pmo-docs -a gemini-cli -g
```

Or manually copy `skills/pmo-docs/` from the release archive below into `~/.agents/skills/pmo-docs` or `~/.gemini/skills/pmo-docs` (global), or `.agents/skills/pmo-docs` or `.gemini/skills/pmo-docs` (workspace).

</details>

<details>
<summary><b>Other agents and manual release install (no Node.js)</b></summary>

Install via `npx skills` (replace `<agent>` with `cursor`, `github-copilot`, `opencode`, or another [supported agent](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)):

```sh
npx skills add kmutahar/pmo-docs -a <agent> -g
```

Without Node.js, copy the skill folder from the release tag into `~/.agents/skills/pmo-docs` (replace `~/.agents/skills` with `~/.gemini/config/skills` for Antigravity IDE, `.agents/skills` for one project only, or your agent's skills folder):

```sh
mkdir -p ~/.agents/skills
tmp=$(mktemp -d)
curl -fsSL https://github.com/kmutahar/pmo-docs/archive/refs/tags/v1.11.0.tar.gz | tar -xz -C "$tmp" \
  && [ -f "$tmp/pmo-docs-1.11.0/skills/pmo-docs/SKILL.md" ] \
  && rm -rf ~/.agents/skills/pmo-docs \
  && cp -R "$tmp"/pmo-docs-1.11.0/skills/pmo-docs ~/.agents/skills/pmo-docs
rm -rf "$tmp"
ls ~/.agents/skills/pmo-docs/SKILL.md ~/.agents/skills/pmo-docs/scripts
```

Restart the agent or open a new session and ask it to list its skills. `pmo-docs` should appear. You can also download `pmo-docs-<version>.zip` from the [GitHub release](https://github.com/kmutahar/pmo-docs/releases) and unzip it into `~/.agents/skills/`.

</details>

| Agent | Status |
| --- | --- |
| Claude Code | verified |
| Antigravity (`agy`) | verified |
| Codex | tested; works from `~/.agents/skills` |
| Gemini CLI, Cursor, Copilot | untested |

### Let an agent install it

Paste this into any coding agent. It reads [`docs/INSTALL_FOR_AGENTS.md`](docs/INSTALL_FOR_AGENTS.md), looks for existing copies, shows its plan, asks before every write, then installs and verifies.

```text
Read the raw text of https://raw.githubusercontent.com/kmutahar/pmo-docs/v1.11.0/docs/INSTALL_FOR_AGENTS.md (curl it, do not work from a summary), then follow it exactly to install and verify the pmo-docs skill for the agent you are running in. Respond in the user's language.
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

Pull requests are welcome against `dev`. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for how to pick up an issue, run tests and open a PR, and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) for community standards.

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for the full text. Also: [privacy policy](PRIVACY.md) and [terms](TERMS.md).
