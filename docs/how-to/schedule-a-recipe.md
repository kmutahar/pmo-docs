# How to schedule a recurring recipe

Use this guide to record a recurring recipe (such as `weekly-status`, `monthly-status`, `month-start`, `overdue-report`, `docs-audit`, or a custom playbook) in `pmo/config.yaml` and install the schedule (a crontab line or an agent scheduler command) that drafts it unattended.

**Prerequisites:** An initialised `pmo/` folder on a trusted machine, with your agent CLI installed and working in the project folder. For which recipes are schedulable, see the [scripts and recipes reference](../reference/scripts.md#named-recipes).

## 1. Choose the recipe and timing

Pick a schedulable recipe and local run time:

- **Schedulable recipes:** `weekly-status`, `monthly-status`, `month-start`, `overdue-report`, `docs-audit`, or a custom playbook under `pmo/playbooks/<name>.md`.
- **Not schedulable:** `release-notes` and `team-review` require a person present and cannot be scheduled.
- **View refresh only (no agent):** if you only want views kept fresh without drafting documents, skip straight to step 4.

## 2. Record the schedule in `pmo/config.yaml`

Ask your agent `"schedule weekly-status every Monday at 08:00"`. The agent shows the entry it plans to add to `pmo/config.yaml` and waits for your yes:

```yaml
schedule:
  - { recipe: weekly-status, when: "Mon 08:00" }
```

Validate the updated config:

```sh
pmo/bin/pmo render_views --check
```

## 3. Install the schedule yourself

`pmo-docs` never edits your crontab or installs hooks. Copy the command the agent prints and install it yourself (for example with `crontab -e`, or via your agent harness's built-in scheduler).

> **Warning:** An unattended scheduled run drafts only and never finishes, publishes or commits, **but** granting `Write` and `Edit` allows the agent to edit any file in the project (not only `pmo/`). Schedule unattended runs only in repositories you trust, never widen `--allowedTools`, and never add permission-skipping flags such as `--dangerously-skip-permissions`.

Example crontab line for Claude Code (replace `/path/to/project` with the absolute project path and use the full path to `claude` if cron's `PATH` omits it):

```sh
0 8 * * 1 cd /path/to/project && claude -p "run weekly-status; draft only, do not finish, publish or commit; for month-start stop after listing the carry-over" --allowedTools "Skill" "Read" "Write" "Edit" "Glob" "Grep"
```

- **Important for Claude Code (`claude -p`):** open the project folder interactively in Claude Code at least once and trust it; otherwise headless runs ignore project allow rules (including `.claude/settings.local.json` from `setup.py --permissions`).
- **Syncing from a git remote first:** if the scheduled run should draft against the latest remote commits, prepend your own `git pull --ff-only &&` before the agent command (`pmo-docs` never pulls).

## 4. Optional: schedule a view refresh without an agent

To regenerate views on a schedule without invoking an LLM, add a plain launcher call to your crontab:

```sh
0 8 * * 1 cd /path/to/project && pmo/bin/pmo render_views
```

## 5. List or stop a scheduled recipe

- **List:** ask `"what is scheduled?"` to view `schedule:` from `pmo/config.yaml`, then run `crontab -l` (or check your harness scheduler) to confirm your installed jobs match.
- **Stop:** ask `"stop weekly-status"`, confirm removing the entry from `pmo/config.yaml`, and then delete the matching line from `crontab -e` (or your harness scheduler) yourself.

## Verify the result

Confirm both the project record and the installed scheduler match, and test the command once in your terminal:

```sh
pmo/bin/pmo render_views --check
crontab -l
```

Expect `registers valid, views current` (exit `0`), the matching cron entry listed by `crontab -l`, and after a test run, a new draft with `status: draft` under `pmo/documents/` (with zero git commits or published copies created).

## Troubleshooting

- **Headless `claude -p` writes nothing and exits without drafting:** Either `--allowedTools` was omitted, or the project folder has not been opened and trusted interactively in Claude Code yet.
- **Cron fails with `claude: command not found`:** Cron runs with a minimal `PATH`. Replace `claude` with its full path from `command -v claude`.
- **Scheduled `month-start` tries to modify registers:** Ensure the prompt includes `"for month-start stop after listing the carry-over"` so it stays draft-only.

## Related

- Reference: [Configuration reference](../reference/configuration.md#schedule), [Scripts and recipes reference](../reference/scripts.md#named-recipes), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About safety, consent and data](../explanation/safety-and-data.md)
- Next step: [How to draft and finish a document](draft-and-finish-a-document.md)
