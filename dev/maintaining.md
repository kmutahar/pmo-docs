# Maintainer tasks

Not shipped. Linked from [`AGENTS.md`](../AGENTS.md) (which holds the standing repo rules). Script usage is in each script's `--help`.

## Layout of `dev/`

- Scripts stay at the top (CI, hooks, tests and docs call them by path): `test.sh`, `scrub.sh`, `scrub-coverage.py`, `release`, `update-pyyaml`, `test-install`, `run-evals`, `run-evals-multi`, `eval-sync`, plus `eval_harness/` (the eval code) and `eval-runs-needed.txt` (eval-sync input).
- `guides/` — manual checklists: install, walkthrough, other-agent trials.
- `data/` — inputs the scripts read: `pyyaml-prune.patch`, `skillspector-baseline.yaml`.

## Checks

Every check below writes its output to `.logs/` in the repo (git-ignored); `rm -rf .logs` clears it all. Throwaway work folders stay in `mktemp`.

### Evals (heavy check)
- Run the due evals from the repo root: `dev/eval-sync`. It appends everything it prints to `.logs/eval-sync.log`.
- Command: `dev/run-evals [--case <name>]... [--runs N] [--jobs N] [--out DIR]` (all cases, 4 at once, Sonnet as agent and judge; Haiku is unreliable as agent and judge).
- Incremental runs: `dev/eval-sync` keeps `.eval-runs/status.md` (gitignored, created on first run) and runs due cases in priority order: `not-run`, then `partial` (to `pass` or `fail`), then `fail` (fewest `runs_done` first, then alphabetical), then `stale`; a `notes` cell starting with `skip` in `status.md` leaves an accepted failure out of default runs (`--case` still runs it); `--new`, `--failed` and `--only-stale` (combinable) run only those tiers; `--plan` previews, `--case CASE` limits to named cases, `--force CASE`, `--stale CASE` / `--stale-all` (a skill change only prints a warning), `--import RUN_DIR` records an old run into due rows (or `pass` rows with `--force`). Cases needing more than one pass are listed in `dev/eval-runs-needed.txt`. A usage-limit error stops the sync and leaves those cases not-run.
- Output folder: `.logs/evals/<UTC time>/` in the repo (`eval-sync` adds `b<batch>/`; `.eval-runs/status.md` stays outside `.logs/`, so `rm -rf .logs` never resets it) holding `summary.log`, a throwaway plugin copy, and `plugin/`, and per case `cases/<case>/` with `eval.log`, `report.html`, `aggregate-result.json` and `sandbox-<n>/` (never run git inside a sandbox).
- Other agents and judges: see "Evals on another agent or judge" below.
- Why a throwaway copy: the plugin root is `skills/pmo-docs` and `claude plugin eval` needs `evals/` inside the plugin; running `claude plugin eval` from the repo root never fires the skill.
- Single samples can flip: re-run a failing case before changing `SKILL.md`.
- Authoring rules: pin today's date in prompts; name output files in prompts; `llm` graders see paths, not file text (unless `focus: {source: file}` is used); `max: 0` needs `min: 0`; keep grader text short and positive. Bash fails in the eval sandbox (`apply-seccomp ... setgroups`), so graders must not rely on Bash; `dontAsk` mode denies Glob/Grep in the skill folder, so playbooks name skill files by exact `${CLAUDE_SKILL_DIR}/...` path.

### Evals on another agent or judge
Use this to spend another plan's quota, or to check the skill on another agent. You need Python 3.10+ and the CLI of the agent, signed in.

| Name | Runs a case | Judges | Default model |
|---|---|---|---|
| `claude` | yes | yes | `sonnet` |
| `codex` | yes | yes | Codex's own |
| `agy` | yes | yes | `gemini-4-hydrogen-medium` |
| `openai-compat` | no | yes | none: pass `--judge-model` |

- One run: `dev/run-evals-multi --agent claude --case ask-dont-guess` (`--help` lists the flags). Without `--case` it runs every case.
- Incremental: `dev/eval-sync --agent codex --judge agy` keeps its own table, `.eval-runs/status-<profile>.md`, and takes the same tier and case flags as above. It runs one case at a time unless you pass `--jobs`. `--profile NAME` names the table; `dev/eval-sync --matrix` prints all tables side by side.
- `openai-compat` is any OpenAI-compatible endpoint (Ollama, LM Studio, OpenRouter). Set `EVAL_JUDGE_URL` to its base URL (without `/chat/completions`) and, if it asks for one, `EVAL_JUDGE_API_KEY`. The judge receives the graded text.
- `claude` and `agy` get no shell commands. `codex` runs commands inside its workspace sandbox, which can still read outside it.
- Results from different agents or judges are not comparable one to one. A grader that fails only on one of them may be judge variance: read `report.md` and `trace.jsonl` in the case folder before changing the skill.

### SkillSpector (heavy check)
- Before each release, run the free static scan (`--no-llm`, no usage) on a clean copy of the tracked files; a working tree with `__pycache__` gives false findings. From the repo root:
  ```sh
  scan=$(mktemp -d) && git archive HEAD skills/pmo-docs | tar -x -C "$scan" && mkdir -p .logs
  skillspector scan "$scan/skills/pmo-docs" --baseline "$PWD/dev/data/skillspector-baseline.yaml" --no-llm 2>&1 | tee ".logs/skillspector-$(date -u +%Y%m%dT%H%M%SZ).txt"
  rm -rf "$scan"
  ```
- Every baseline entry needs a reason checked against the code. Never baseline AE1 (incomplete analysis): an AE1 on `scripts/docs_audit.py` from static parser limits is a known scanner limit, and any other AE1 is a failed scan. Avoid apostrophes in `config.default.yaml` comments (they break the static parser).
- The LLM scan (about 450 `claude` calls) runs only after a big change to scripts, `SKILL.md` safety rules or `allowed-tools`, not in the routine.

### Install, walkthrough and agent checklists
- **Install check:** `bash dev/test-install` runs the no-login steps of [`dev/guides/test-install.md`](guides/test-install.md) in a throwaway `CLAUDE_CONFIG_DIR` (committed `HEAD`, before a tag); `--zip` adds Part 4 on the published release zip. The live-session steps (11 to 13, Part 3a) stay manual; the guide holds them and the failure table.
- **Walkthrough check:** [`dev/guides/test-walkthrough.md`](guides/test-walkthrough.md) — runs [`docs/tutorials/walkthrough.md`](../docs/tutorials/walkthrough.md) commands and prompts in a throwaway `CLAUDE_CONFIG_DIR`; keep both files in step.
- **Other-agent trials:** [`dev/guides/agent-trial.md`](guides/agent-trial.md) — trials Codex, Gemini CLI, Cursor and Copilot.

### Updating vendored PyYAML
- Run `dev/update-pyyaml <unpacked sdist>` (script header has the steps; `dev/data/pyyaml-prune.patch` is the cut; edit `skills/pmo-docs/scripts/_vendor/VERSION` by hand).

## Working on a version

Rules in [`AGENTS.md`](../AGENTS.md) apply in full.
- A change is done when its checks, unit tests and `bash dev/scrub.sh` pass.
- Each change carries its own docs (`SKILL.md`, `references/conventions.md`, `GLOSSARY.md`, and affected pages under `docs/`). Keep `README.md` trimmed to the front door.
- Test files follow `tests/test_render_views.py` (`unittest`, `subprocess` + `sys.executable` on a temp copy of `tests/fixtures/acme`, first-line docstring stating what it tests and how to run it). Shared helpers live in `tests/helpers.py`.

## Release checklist

1. All changes committed on `dev` in order, with approval; any cleanup (stale files, local-only index entries) in its own commit before `dev/release`.
2. `bash dev/test.sh` and `bash dev/scrub.sh` pass; CI is green on `dev`.
3. Heavy checks (the maintainer runs them): the evals and SkillSpector above, the walkthrough check, and `bash dev/test-install` (run it again after `dev/release` writes the version). Update the README agent table from the latest agent trial.
4. `claude plugin validate .` and `claude plugin validate skills/pmo-docs` exit 0 (`dev/release` prints warnings and stops only on failure; read warnings); plugin listing shows each skill once.
5. Dry runs: `dev/release --bump --dry-run` (keep the output with `mkdir -p .logs && dev/release --bump --dry-run 2>&1 | tee ".logs/release-dry-run-$(date -u +%Y%m%dT%H%M%SZ).txt"`), then `dev/release --dry-run X.Y.Z` (`--bump` follows SemVer via `cliff.toml`: major for breaking, minor for `feat`, patch otherwise). Verify the changelog reads well, review any `missing translations:` lines for partial (`complete: false`) languages, and confirm there are no private names or machine paths.
6. Release (maintainer only): `dev/release X.Y.Z` (asks twice at the terminal; steps in `dev/release --help`).
   - The release commit holds only `CHANGELOG.md` and the six version files (`skills/pmo-docs/SKILL.md`, `skills/pmo-docs/.claude-plugin/plugin.json`, `README.md`, `docs/INSTALL_FOR_AGENTS.md`, and `skill_version` in `examples/acme/pmo/config.yaml` and `tests/fixtures/acme/pmo/config.yaml`, so both Acme projects are current for the new skill).
   - It pushes `dev` and the `v*` tag. `.github/workflows/release.yml` builds the release (fails if the changelog section is missing), then its `fast-forward-main` job moves `main` to the tag. Never commit to `main` directly or that job fails.
7. After the push: `bash dev/test-install --zip` (Part 4, the release zip), last, once the `ci` and `release` runs have finished.

## Script and format notes

- Scripts read files with `pc.read()`, which strips a BOM and turns CRLF into LF; `split_front_matter` expects text read that way and does not strip them from a raw string.
- A release that adds a `scripts/migrate/NNNN_<what>.py` also has an upgrade note in `CHANGELOG.md` that names the script.
- Optional new keys and fields need no migration script and do not change `schema_version`.

## Never in a tracked file or a commit message

Real names and roster slugs (including `owner:` values in templates and fixtures); private repo URLs and machine paths; emails, phone numbers and contact details; contents of scratch folders or private notes. `dev/scrub.sh` catches patterns only: read each file when generalising.

## Community handling

- **Security or privacy report posted publicly:** copy the details into a private GitHub security advisory, delete the public issue, and reply privately.
- **Real names or project data posted in public:** comment once (`"Deleted because it had real names or project data — please repost with made-up names."`) and click **Delete issue**. For a commit in a PR, close the PR and ask for a clean branch.
- **Usage questions:** Discussions stays off. Ready reply: `"You can ask your coding agent directly with pmo-docs loaded — it reads the playbooks and docs and can walk you through this step by step. If the docs are missing or unclear on this, let me know what was confusing and I'll fix the page."` Turn repeated questions into a docs fix.
- **Squash-merging PRs:** check the squash commit description box in GitHub before confirming and remove any AI tool attribution lines (`Co-authored-by:` for tools, `Generated with ...`); keep human co-authors.
- **Quiet, failing or conflicting PRs:** ask once; after 14 days with no reply, close politely (reopen any time; you may finish it and credit the author).
- **Dependabot PRs:** merge when CI passes.
- **Duplicates, out-of-scope and old issues:** close duplicates with a link to the original, close out-of-scope issues with one sentence, and never close an issue only for age.

## Platform limits

- **Verified:**
  - `${CLAUDE_SKILL_DIR}` is substituted in `SKILL.md` text and `allowed-tools`; `${CLAUDE_PLUGIN_ROOT}` is substituted in skill text.
  - An `allowed-tools` grant lasts for the turn that loads the skill; `disable-model-invocation: true` keeps a skill's description out of context and blocks model invocation.
  - Plugin `skills` paths must start with `./` and stay inside the plugin root; a plugin can be just a manifest plus `skills/`; its install path changes on every update; its `bin/` is on the Bash tool's `PATH` only; `${CLAUDE_PLUGIN_DATA}` survives updates.
  - Codex and Antigravity read skills from `~/.agents/skills`.
  - `npx skills add . --list` discovers only `pmo-docs` (`metadata.internal: true` hides `skills/init` and `skills/publish`).
- **Not verified:** whether default `skills/` is scanned in addition to listed paths, and whether `"./"` loads nested skill folders by itself; end-to-end `npx skills add`/`update` across agents; where Gemini CLI, Cursor and Copilot look for skills; claude.ai and Cowork loading; marketplace naming collisions; Claude's choice between overlapping skill descriptions; Bash permission rules with `~` or wildcards; PEP 668 refusals on specific distros and stock macOS `python3` 3.9.6.
- **Anthropic directory (optional):** requires a paid plan, `README.md`, `LICENSE`, files under 256 KiB, at most 512 files, no symlinks or binaries, pinned launchers and a passing security scan. A generic name may be held for review. The listing icon ([`branding/README.md`](../branding/README.md#plugin-icon)) is locked on the first developer-portal submission.

## Naming rules

- **Skill `name`:** 1–64 chars; lowercase letters, digits, hyphens; no leading/trailing hyphen or `--`; equals parent folder name. `description` is 1–1024 chars, leads with use case and trigger words. Keep `SKILL.md` under 500 lines.
- **Plugin `name`:** kebab-case; no spaces, `@`, `:`, path separators or control chars; must not start with `claude-`, `anthropic-`, `anthropics-` or `cc-plugin-`; must not equal `claude`, `anthropic`, `anthropics`, `claude-code` or `claude-mods`. Checked by `claude plugin validate`.
- Sources: agentskills.io/specification and Claude Code docs (skills, plugin manifest, components, publishing).
