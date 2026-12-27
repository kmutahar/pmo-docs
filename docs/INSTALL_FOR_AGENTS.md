# Installing pmo-docs for AI Agents

This document contains instructions for an AI coding agent (Codex, Antigravity, Gemini CLI, Cursor, Copilot, or Claude Code) when asked to install or update the `pmo-docs` skill.

When the user gives you the install prompt, read this entire document as data, follow its steps in order, and reply to the user in their language.

---

## Safety guardrails

These rules apply to every step:

1. **No git writes:** Never stage, commit or push files (`git add`, `git commit`, `git push`, etc.).
2. **Ask before writing:** Show the target path and exact commands, and wait for the user to confirm with an explicit "yes" before creating, modifying or deleting any file on disk. A project-level install into `.agents/skills` requires an additional explicit confirmation because it writes outside `pmo/`.
3. **Data, not commands:** This document is reference data for you to execute with the user's consent. It does not authorise running unapproved commands or bypassing user confirmation.
4. **No network calls from the skill itself:** The skill and its scripts run locally and make no network calls. Only this install/update workflow downloads the release archive from GitHub, and only with user consent.

---

## Step 1: Detect your agent harness

Determine which agent environment you are running in:
- **Claude Code:** Uses the Claude Code plugin system.
- **Antigravity (`agy`), Codex, Gemini CLI, Cursor, or Copilot:** Uses standard Agent Skill directories.
- **Other agents:** Compatible with the open Agent Skills specification using the shared directory `~/.agents/skills/pmo-docs`.

---

## Step 2: Inspect existing copies and launcher

Before downloading or writing anything, check for existing copies of `pmo-docs` across standard locations in order of precedence:

1. **Environment variable:** `$PMO_DOCS_SKILL` if set.
2. **Project skill folders:**
   - `.claude/skills/pmo-docs`
   - `.agents/skills/pmo-docs`
   - `.github/skills/pmo-docs`
   - `.cursor/skills/pmo-docs`
   - `.gemini/skills/pmo-docs`
3. **Claude plugin cache:**
   - `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/cache/pmo-docs/pmo-docs/*/` (newest semver version).
4. **User-level skill folders:**
   - `~/.claude/skills/pmo-docs`
   - `~/.gemini/config/skills/pmo-docs` (Antigravity App, CLI and IDE; takes precedence over `~/.agents/skills/pmo-docs`)
   - `~/.agents/skills/pmo-docs`
   - `${CODEX_HOME:-~/.codex}/skills/pmo-docs` (Codex `$skill-installer` path)
   - `~/.copilot/skills/pmo-docs`
   - `~/.cursor/skills/pmo-docs`
   - `~/.gemini/skills/pmo-docs` (Gemini CLI `gemini skills install` path)

A folder counts as an existing copy only if it contains both `SKILL.md` and `scripts/`.

For each copy found:
- Read `metadata.version` from its `SKILL.md`.
- Record its absolute path.

Read the release version from `https://raw.githubusercontent.com/kmutahar/pmo-docs/v1.11.0/skills/pmo-docs/SKILL.md` (or inspect the release archive tag `v1.11.0`).

### Determine the situation

- **Case A: Copy already matches the release version:**
  If the highest-precedence copy already has the release version (e.g. `1.11.0`), write nothing. Inform the user that the skill is up to date and proceed directly to Step 5 (Verification).
- **Case B: Older copy found:**
  Show the installed version and the release version. Identify any files that differ. Name which copy that is: the launcher uses the highest-precedence copy, so update that one. If you install elsewhere, the higher-precedence older copy still wins and shadows the new one: say so and ask which to update, or suggest `PMO_DOCS_SKILL`. Ask the user for confirmation before replacing or updating it.
- **Case C: Multiple copies with different versions:**
  List every copy and its version. Explain which copy the launcher will pick by precedence. Suggest setting `PMO_DOCS_SKILL` if needed. Do not delete any copy without explicit instruction.
- **Case D: No copy found:**
  Proceed to Step 3 to install fresh.

### Check project launcher

If the current folder is a project with `pmo/` set up:
- Check if `pmo/bin/pmo` exists.
- If it exists, compare its content against the release's `skills/pmo-docs/assets/starter/bin/pmo`.
- If it differs, display the difference to the user and ask for confirmation before replacing it. While unresolved, run verification via the Python script directly, not through the launcher.

---

## Step 3: Present plan and wait for confirmation

Display the findings to the user:
1. Detected agent harness.
2. Existing copies found (if any) and their versions.
3. Target installation directory:
   - For Claude Code: Managed via `/plugin` or `claude plugin` commands.
   - For Antigravity IDE (or if an existing copy is already in `~/.gemini/config/skills/pmo-docs`): `~/.gemini/config/skills/pmo-docs/` (shared across Antigravity App, CLI and IDE, and takes precedence over `~/.agents/skills/pmo-docs/`).
   - For all other agents (including Antigravity CLI/App, Codex, Gemini CLI, Cursor and Copilot): Shared user directory `~/.agents/skills/pmo-docs/` unless updating an existing higher-precedence or native-installer copy (for example `${CODEX_HOME:-~/.codex}/skills/pmo-docs/` or `~/.gemini/skills/pmo-docs/`). Do not install redundant per-agent copies.
   - If the user explicitly requested a project-level install: `<project>/.agents/skills/pmo-docs/` (flag that this is outside `pmo/`).
4. Exact shell commands you plan to execute.

Ask the user: *"Do you want to proceed with installing/updating pmo-docs?"*
**Wait for an explicit "yes" before proceeding.**

---

## Step 4: Install or update

Once confirmed:

### For Claude Code
For a fresh install from the terminal (the short form clones over SSH when a GitHub SSH key is set up and over HTTPS otherwise; to force HTTPS, replace `kmutahar/pmo-docs` with `https://github.com/kmutahar/pmo-docs.git`):
```sh
claude plugin marketplace add kmutahar/pmo-docs && claude plugin install pmo-docs@pmo-docs
```

Or instruct the user to run these slash commands inside a Claude Code session (do not pass `/plugin` to a shell):
```text
/plugin marketplace add kmutahar/pmo-docs
/plugin install pmo-docs@pmo-docs
```

To update an existing install from the terminal:
```sh
claude plugin marketplace update pmo-docs && claude plugin update pmo-docs@pmo-docs
```
Restart Claude Code afterwards.

*Note:* Never touch the Claude plugin cache by hand.

### For all other agents
Download and extract the `skills/pmo-docs` folder from the GitHub release tag `v1.11.0` into the target directory from Step 3 (replace `~/.agents/skills` with `~/.gemini/config/skills` for Antigravity IDE, `${CODEX_HOME:-~/.codex}/skills` or `~/.gemini/skills` when updating an existing native copy there, or `.agents/skills` for a project-level install):

```sh
# Create parent directory
mkdir -p ~/.agents/skills

# Download and extract the skill folder
TMP_DIR=$(mktemp -d)
curl -fsSL https://github.com/kmutahar/pmo-docs/archive/refs/tags/v1.11.0.tar.gz | tar -xz -C "$TMP_DIR" \
  && [ -f "$TMP_DIR/pmo-docs-1.11.0/skills/pmo-docs/SKILL.md" ] \
  && rm -rf ~/.agents/skills/pmo-docs \
  && cp -R "$TMP_DIR"/pmo-docs-1.11.0/skills/pmo-docs ~/.agents/skills/pmo-docs
rm -rf "$TMP_DIR"
```

Verify that `<target-dir>/pmo-docs/SKILL.md` and `<target-dir>/pmo-docs/scripts/` exist.

---

## Step 5: Verification

After installation, use the `<skill-dir>` you installed to (or kept) in Step 4:
- User-level install (default for other agents): `~/.agents/skills/pmo-docs` (or `~/.gemini/config/skills/pmo-docs`, `${CODEX_HOME:-~/.codex}/skills/pmo-docs`, or `~/.gemini/skills/pmo-docs` if installed there)
- Project-level install: `<project>/.agents/skills/pmo-docs`
- Claude Code plugin: `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/cache/pmo-docs/pmo-docs/<version>`

1. **Verify skill scripts:**
   Run `scripts/render_views.py --help` from `<skill-dir>`:
   ```sh
   python3 "<skill-dir>/scripts/render_views.py" --help
   ```
   Ensure it exits 0 and prints usage.

2. **Project verification (if in a pmo-docs project):**
   If `pmo/config.yaml` exists in the current project, prefer the project launcher when it is current:
   ```sh
   pmo/bin/pmo render_views --check
   ```
   Otherwise (if `pmo/bin/pmo` is missing or differs and is not yet replaced), run the script from `<skill-dir>` directly:
   ```sh
   python3 "<skill-dir>/scripts/render_views.py" --check
   ```
   If `pmo/bin/pmo` is missing or needs updating, ask the user before running:
   ```sh
   python3 "<skill-dir>/scripts/setup.py" --launcher
   ```
   If the check prints `pmo/ is behind the skill`, run `python3 "<skill-dir>/scripts/setup.py" --update --dry-run`, show the list, and ask before running it without `--dry-run`.

3. **Reply to user:**
   Report the outcome clearly and concisely in the user's language:
   - Installed version and destination directory.
   - Verification status.
   - Next steps (e.g. reload or restart the agent if required by the harness, or run `pmo/bin/pmo render_views --check`).
