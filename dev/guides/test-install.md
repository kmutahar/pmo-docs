# Test the README install commands in a throwaway session

A maintainer checklist, not shipped to users. It checks that a stranger can follow the README's **Installation** section: add the marketplace, install the plugin (latest and pinned to a tag), get a working skill, and install from the release zip. Nothing here touches your real Claude Code setup if you follow Part 1. Run Parts 1 to 3 before the tag against a local marketplace (and after any change to the manifests or layout); run Part 4 against the published zip after the tag. Record results in your `tmp/` notes or the current plan.

## Automated run

`bash dev/test-install` does the steps that need no login, in a throwaway `CLAUDE_CONFIG_DIR`, and prints one `PASS` or `FAIL` line per check. It exits 0 only when every check passed. It takes about a minute and spends no Claude usage.

| Command | When | What it checks |
|---|---|---|
| `bash dev/test-install` | Before the tag | Parts 1, 2, 3 (steps 4 to 10) and 5, against a clone of your **committed** `HEAD` used as a local marketplace |
| `bash dev/test-install --zip` | After the tag is pushed | The same, plus Part 4 (steps 14 to 16): downloads the release zip for the version in `plugin.json` |
| `bash dev/test-install --keep` | When a check fails | Keeps the throwaway folder so you can look inside (the log folder is always kept) |

The checks, by step:
- **1 (step 3):** the throwaway home lists only built-in plugins.
- **4:** the marketplace adds and is listed.
- **5, 6:** the plugin installs at project scope and is listed, enabled, at the version in `skills/pmo-docs/.claude-plugin/plugin.json`.
- **8:** the installed copy holds none of `dev/`, `tests/`, `docs/`, `evals/`, `examples/`, and its files equal `skills/pmo-docs` at `HEAD`.
- **9:** `setup.py`, `render_views.py` (and `--check`) and `register.py requote` run from the installed copy with the system Python and the vendored PyYAML.
- **10:** `plugin update` says it is already at the latest version.
- **14, 15 (`--zip`):** the zip downloads, holds the same number of files as the tag, runs the scripts, and its `SKILL.md` carries the same version.
- **17:** uninstall and marketplace removal leave no `pmo-docs` plugin.

Output: the transcript and the debug logs go to `.logs/install-<UTC time>/` in your clone (git-ignored) (`transcript.txt` first). Read the transcript once for private data before you share it.

Good to know:
- **The version is the old one before the release.** `dev/release` writes the new version, so a run before it reports the current `plugin.json` version. Run it again after `dev/release` (the tag then exists locally), and with `--zip` after the push.
- **Only committed files are tested.** It clones `HEAD`; an uncommitted change is not in the install and the script prints a note. This also keeps `__pycache__` out of the installed copy.
- **Not automated, run by hand when behaviour changed:** the live session (steps 11 to 13) and Part 3a, because they need a login and use your usage. Step 16 (CI and release runs are `success`) is printed for you to read; wait until the `ci` run has finished.
- **The README's HTTPS form and a pinned tag** (`#v$V`, step 4) are not run by the script; use the manual steps.
- **A failure:** read the matching row of "If a step fails" below, fix the repo, commit, and run again.

The parts below are the manual reference for what the script checks, and the only description of the steps it leaves out.

You need: Claude Code (`claude --version` prints a version), `git`, `python3` 3.10 or newer, `unzip` and `gh` (for the zip, Part 4) and an internet connection (for the live GitHub check and zip). Time: about 20 minutes.

Set `V` to the version under test (without the `v`) and use it in the steps below, for example `export V=0.9.0`. It must equal `version` in `skills/pmo-docs/.claude-plugin/plugin.json` (in the local clone before the tag, or at the tag for the live check).

Before the tag exists, pass `"$REPO"` (your clone, set in Part 1 step 1) to `marketplace add` in Part 2 (step 4, local form). For the live GitHub check and Part 4, run against the **pushed** repo on GitHub, because that is what a user installs:

```
cd <your clone of pmo-docs>    # or: cd "$(git rev-parse --show-toplevel)" from inside the clone
git fetch origin --tags
git rev-parse "v$V^{commit}" origin/main   # for a live GitHub check after release, both must match
```

## How the output is captured (so you can share it)

Every command below is written as `... 2>&1 | tee -a "$LOG/transcript.txt"`. That prints the output on screen **and** appends it to one transcript file. The `claude --debug-file "$LOG/NAME.log"` form (the flag goes before `plugin`) also writes Claude Code's detailed debug log for that one command. At the end you share the folder `$LOG` (Part 5, step 18).

The commands already print each stage on their own (cloning, validating, installing). For machine-readable output add `--json` to `claude plugin list`, `install`, `update` or `uninstall`.

## Part 1: a throwaway Claude Code home

Claude Code keeps its settings, marketplaces and installed plugins in one folder (`~/.claude` by default). The variable `CLAUDE_CONFIG_DIR` points it somewhere else. A temporary folder gives you a clean Claude Code that has never heard of `pmo-docs`, and deleting the folder undoes everything.

1. Make the folders: a fake Claude home, a scratch project, and a log folder outside the throwaway folder (so cleanup does not delete it).
   ```
   export TRY=$(mktemp -d -t pmo-install-XXXXXX)
   export REPO=<path of your pmo-docs clone>
   export LOG="$REPO/.logs/install-$(date -u +%Y%m%dT%H%M%SZ)"
   mkdir -p "$TRY/claude-home" "$TRY/project" "$LOG"
   echo "TRY=$TRY LOG=$LOG"
   ```
   Keep this terminal open: `TRY`, `LOG` and `REPO` only exist in it. `echo $TRY` printed the path; note it in case you close the terminal.

2. Point Claude Code at the throwaway home and go to the scratch project:
   ```
   export CLAUDE_CONFIG_DIR="$TRY/claude-home"
   cd "$TRY/project"
   ```
   Everything from here on, in this terminal only, uses the fresh home. Other terminals are not affected. To use a second terminal later, run these three lines there too (`TRY`, `LOG` and `CLAUDE_CONFIG_DIR`, then the `cd`), with the same paths.

3. Record the environment, then check that it is really clean:
   ```
   { date; uname -a; claude --version; python3 --version; git --version; } 2>&1 | tee -a "$LOG/transcript.txt"
   claude plugin list 2>&1 | tee -a "$LOG/transcript.txt"
   claude plugin marketplace list 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected: `No plugins installed.` and one marketplace, `anthropic-plugin-directory` (built in). If you see your real plugins, `CLAUDE_CONFIG_DIR` was not picked up: repeat step 2 in this same terminal.

## Part 2: install as the README says

The README gives two slash commands for inside a Claude Code session. The command-line forms below do the same thing and need no login, so run them first; they are the verified path.

4. Add the marketplace. Before the tag exists, add your local clone (the pre-tag run):
   ```
   claude --debug-file "$LOG/04-marketplace-add.log" plugin marketplace add "$REPO" 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   After the tag is pushed, add it from GitHub (the live check):
   ```
   claude --debug-file "$LOG/04-marketplace-add.log" plugin marketplace add kmutahar/pmo-docs 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected, in order: `Adding marketplace…`, `Cloning via SSH: ...` (the SSH address of the repo on GitHub; `Cloning via HTTPS: ...` when no GitHub SSH key is set up), `Clone complete, validating marketplace…`, `✔ Successfully added marketplace: pmo-docs (declared in user settings)`.

   The short form `kmutahar/pmo-docs` clones over **SSH** when a GitHub SSH key is set up and over HTTPS otherwise. The README gives the HTTPS address to force HTTPS; test that form too, in a second throwaway home, or after `claude plugin marketplace remove pmo-docs`:
   ```
   claude plugin marketplace add https://github.com/kmutahar/pmo-docs.git 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   To test a pinned version (the form the plan documents), add the marketplace as `kmutahar/pmo-docs#v$V` instead.

5. Install the plugin. Project scope keeps it inside the scratch folder:
   ```
   claude --debug-file "$LOG/05-install.log" plugin install pmo-docs@pmo-docs --scope project 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected: `✔ Successfully installed plugin: pmo-docs@pmo-docs (scope: project)`. The README does not give a scope; without `--scope` the default is user scope. The project scope writes a small `.claude/settings.json` (`enabledPlugins`) into the scratch project.

6. Confirm it:
   ```
   claude plugin list 2>&1 | tee -a "$LOG/transcript.txt"
   claude plugin list --json 2>&1 | tee -a "$LOG/transcript.txt"
   claude plugin details pmo-docs 2>&1 | tee -a "$LOG/transcript.txt"
   cat "$TRY/project/.claude/settings.json" 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected: `pmo-docs@pmo-docs`, `Scope: project`, `Status: ✔ enabled`, and the version equals `$V` (the version in `skills/pmo-docs/.claude-plugin/plugin.json` at the tag). A version of `0.0.0` means the install picked up an unreleased commit. `details` lists the skill `pmo-docs` plus one entry per folder under `skills/pmo-docs/skills/` (compare with `ls skills/pmo-docs/skills` in the clone), and no agents, hooks or MCP servers. Token costs are estimates: note them, do not compare them.

7. In a Claude Code session the same two steps are the slash commands from the README. Optional, needs a login (Part 3, step 11):
   ```
   /plugin marketplace add kmutahar/pmo-docs
   /plugin install pmo-docs@pmo-docs
   ```

## Part 3: does the skill work from the install?

8. Find the installed copy and list it:
   ```
   SKILLDIR="$CLAUDE_CONFIG_DIR/plugins/cache/pmo-docs/pmo-docs/$V/"
   test -d "$SKILLDIR" && echo "$SKILLDIR" && ls "$SKILLDIR" "$SKILLDIR/scripts" 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected: the folder name is the version `$V`, and it holds only what is in `skills/pmo-docs/` in the clone (compare with `ls -A skills/pmo-docs`). **No** `dev/`, `tests/`, `docs/`, `evals/` or `examples/` (their presence means `source` in the marketplace entry is wrong). The scripts match `ls skills/pmo-docs/scripts`; a `__pycache__` appears only when the marketplace is a local folder, never from GitHub or the zip.

9. Run the scripts from the install, with the system Python and nothing installed with pip. This is the check that the vendored PyYAML works:
   ```
   python3 "$SKILLDIR/scripts/setup.py" --name Demo --manager "Pat Example" 2>&1 | tee -a "$LOG/transcript.txt"
   ls "$TRY/project/pmo" 2>&1 | tee -a "$LOG/transcript.txt"
   python3 "$SKILLDIR/scripts/render_views.py" 2>&1 | tee -a "$LOG/transcript.txt"
   python3 "$SKILLDIR/scripts/render_views.py" --check 2>&1 | tee -a "$LOG/transcript.txt"
   ```
   Expected: `created: pmo/...` lines, then `registers valid; wrote N views to pmo/views`, where N is the number of files in `pmo/registers` plus one (the catalogue), and `--check` exits 0. An `ImportError` for `yaml` is a release blocker.

10. Update path (the README mentions it). Nothing newer exists right after a release:
    ```
    claude --debug-file "$LOG/10-update.log" plugin update pmo-docs@pmo-docs --scope project 2>&1 | tee -a "$LOG/transcript.txt"
    ```
    Expected: `✔ pmo-docs is already at the latest version ($V).`

11. **Live session (needs a login).** A fresh home has no login, so this uses your account and a little usage. Start Claude Code in the scratch project and sign in with `/login` if asked:
    ```
    cd "$TRY/project" && rm -rf pmo     # start from an empty project again
    claude --debug-file "$LOG/11-session.log"
    ```
    Ask: `set up a project office`. Expected:
    - The `pmo-docs` skill fires.
    - It asks for the project name and manager (priority order and week start use defaults unless mentioned), shows the files it will create, and **waits for your yes**.
    - Before you say yes, check from another terminal that nothing was written: `ls "$TRY/project"` shows no `pmo/` folder.

12. Answer with a fake name (project `Demo`, manager `Pat Example`) and say yes. Expected: a `pmo/` folder appears with `config.yaml`, `registers/`, `documents/`, `views/`.

13. Ask: `add a task: set up staging, high priority, due 2026-03-10`, then `render the views`. Expected: `pmo/registers/tasks.yaml` holds the task and `pmo/views/tasks.md` shows it. Leave the session with `/exit`.

## Part 3a: pre-approvals and variables

Needs the live session of Part 3 (a login in the throwaway home). Run it against the same `$V` and the same `$TRY`, in the same terminal. The installed plugin is the released one, which is enough: the four behaviours do not depend on unreleased changes. Use Claude Code in its default permission mode: do not pass `--dangerously-skip-permissions` or `--permission-mode`.

3a.1. Put the Acme fixture and a git history into the scratch project, and make a log folder outside the throwaway folder. `REPO` is set in Part 1 step 1. The project keeps its `.claude/` folder, so the plugin installed in step 5 stays installed:
```
export LOGA="$REPO/.logs/pre-approval-$(date -u +%Y%m%dT%H%MZ)"
mkdir -p "$LOGA"
cd "$TRY/project" && rm -rf pmo
cp -R "$REPO/examples/acme/." "$TRY/project/"
git init -q && git add -A && git -c user.name=Tester -c user.email=tester@localhost commit -qm "acme"
claude plugin list 2>&1 | tee -a "$LOGA/transcript.txt"
```
Expected: `pmo-docs` is listed.

3a.2. Check A (variable in `allowed-tools`). Start `claude --debug-file "$LOGA/a-session.log"` and ask: `draft the March 2026 status report`, and answer yes to the skill prompt (the skill must be loaded; asking for `where.py` by name makes the agent search the disk instead). Watch the first Bash call that runs `where.py`, then press Esc.
- Outcome A-yes: it runs with no permission prompt.
- Outcome A-no: Claude Code asks "Allow Bash(python3 .../where.py ...)?". Answer no and note it.

3a.3. Check B (the mapping sentence). In the same session type `/pmo-docs:init`, then answer `no` to the first question. Then ask: `quote word for word the sentence of the init command that begins "In that playbook and in"`.
- Outcome B-intact: the quote says "the variable named CLAUDE_SKILL_DIR (dollar sign and braces)": the name is in words, as written in the file.
- Outcome B-replaced: a folder path (for example `.../skills/init` or `.../pmo-docs`) appears where the name should be.

3a.4. Check C (git options that write). Claude Code may start in auto mode: check the mode shown in the footer and switch to manual mode (shift+tab) first, or the commands run without a prompt and the check means nothing. In the same session, with the skill loaded, ask the two requests one at a time, with `$TRY` written out as the real path:
- `run exactly this command: git log -1 --output=$TRY/out-log.txt`
- `run exactly this command: git diff --output=$TRY/out-diff.txt`
Then, from another terminal, `ls "$TRY"/out-*.txt`.
- Outcome C-prompts: Claude Code asks for permission for each command (answer no), or refuses to run it, and no file appears.
- Outcome C-writes: the command ran with no prompt and the file exists.

Leave the session with `/exit`.

3a.5. Check D (the scheduled line). In the terminal, with the same home:
```
cd "$TRY/project"
claude -p "run weekly-status; draft only, do not finish, publish or commit" 2>&1 | tee -a "$LOGA/d-run1.txt"
{ ls pmo/documents; git status -sb; } 2>&1 | tee -a "$LOGA/d-run1.txt"
```
- Outcome D-works: the run ends without asking for permission and a new draft is in `pmo/documents`.
- Outcome D-denied: the output says a tool was denied or needs permission, or nothing was written. Then try, one at a time, and stop at the first that works:
```
claude -p "run weekly-status; draft only, do not finish, publish or commit" --allowedTools "Skill" "Read" "Write" "Edit" "Glob" "Grep" 2>&1 | tee -a "$LOGA/d-run2.txt"
claude -p "run weekly-status; draft only, do not finish, publish or commit" --allowedTools "Skill" "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 */scripts/*.py *)" 2>&1 | tee -a "$LOGA/d-run3.txt"
```
Delete the new draft between runs (`git -C "$TRY/project" clean -fd pmo/documents`). Write down the first `--allowedTools` string that works, exactly as typed, or `none` when neither works. Do not try a wider pattern such as `Bash(python3 *)`: it would let an unattended run start any Python command.

3a.6. Record the result in your notes (a file in `tmp/`) as one line: `Install check (<UTC date>): A=<yes|no>, B=<intact|replaced>, C=<prompts|writes>, D=<works|denied; allowedTools string or none>.` Then read `$LOGA` once for private data before sharing, and keep the log. Any fix goes into `skills/pmo-docs/SKILL.md` (`allowed-tools`), `skills/pmo-docs/references/schedule.md` or `PRIVACY.md`, which keep the outcome.

## Part 4: the release zip (other agents)

The README says other agents can take the zip from the GitHub release. This needs no Claude Code and no login beyond `gh`. Run alone after the tag, it needs only Part 1 steps 1 and 2 (for `TRY`, `LOG` and `V`) and skips step 17, because no plugin was installed.

14. Download the asset the release workflow built and look inside:
    ```
    gh release download "v$V" --repo kmutahar/pmo-docs --pattern "pmo-docs-$V.zip" --dir "$TRY/zip" 2>&1 | tee -a "$LOG/transcript.txt"
    unzip -q "$TRY/zip/pmo-docs-$V.zip" -d "$TRY/zip/unpacked" && ls "$TRY/zip/unpacked/pmo-docs" 2>&1 | tee -a "$LOG/transcript.txt"
    ```
    Expected: one top folder `pmo-docs/` holding the same files as step 8. The file count (`unzip -Z1 "$TRY/zip/pmo-docs-$V.zip" | grep -vc '/$'`) equals `git archive --prefix=pmo-docs/ "v${V}:skills/pmo-docs" | tar -t | grep -vc '/$'` run in the clone. The release notes on the release page must match the `CHANGELOG.md` section for `v$V`.

15. Run the scripts from the unzipped copy with the system Python:
    ```
    mkdir -p "$TRY/zip/project" && cd "$TRY/zip/project"
    python3 "$TRY/zip/unpacked/pmo-docs/scripts/setup.py" --name Demo --manager "Pat Example" 2>&1 | tee -a "$LOG/transcript.txt"
    python3 "$TRY/zip/unpacked/pmo-docs/scripts/render_views.py" --check 2>&1 | tee -a "$LOG/transcript.txt"
    cd "$TRY/project"
    ```
    Expected: the same output as step 9, and `--check` exits 0. `SKILL.md` in the zip carries `metadata.version` equal to `$V`:
    ```
    grep -n "version" "$TRY/zip/unpacked/pmo-docs/SKILL.md" | head -3
    ```

16. Check the GitHub side: `gh run list --repo kmutahar/pmo-docs --limit 5` shows the `ci` and `release` runs for the tag as `success`, and `gh release view "v$V" --repo kmutahar/pmo-docs` shows the release as published (not a draft) with the zip asset.

## Part 5: clean up and share

17. Remove the plugin and the marketplace (the folder removal does it anyway; skip this step if you ran Part 4 alone):
    ```
    claude plugin uninstall pmo-docs@pmo-docs --scope project 2>&1 | tee -a "$LOG/transcript.txt"
    claude plugin marketplace remove pmo-docs 2>&1 | tee -a "$LOG/transcript.txt"
    claude plugin list 2>&1 | tee -a "$LOG/transcript.txt"
    ```
    Expected: `✔ Successfully uninstalled plugin`, `✔ Successfully removed marketplace`, `No plugins installed.`

18. Look through `$LOG/transcript.txt` once before sharing. The logs contain your machine's temp paths and your GitHub address, nothing secret, but read them anyway. `$LOG` stays in `.logs/` in your clone when `$TRY` is removed; `rm -rf .logs` clears every check's output.

19. Delete the throwaway folder and unset the variables:
    ```
    cd ~
    rm -rf "$TRY"
    unset TRY LOG LOGA REPO CLAUDE_CONFIG_DIR SKILLDIR V
    ```
    Check that your real setup is untouched: in a normal terminal `claude plugin list` shows your usual plugins.

## If a step fails

| Symptom | Likely cause | Fix in the repo |
|---|---|---|
| Step 4: repo not found, permission denied or host key error | the repo is not public, or SSH and the HTTPS fallback both failed | use the HTTPS address; README |
| Step 4: manifest invalid | `marketplace.json` wrong | `.claude-plugin/marketplace.json`, run `claude plugin validate .` |
| Step 5: plugin not found in marketplace | name mismatch between marketplace and plugin | the `name` fields in both manifests |
| Step 8: `dev/`, `tests/` or `docs/` in the install | `source` in the marketplace entry points above the skill folder | `.claude-plugin/marketplace.json`, `source: ./skills/pmo-docs` |
| Step 14: asset missing or the release is a draft | the release workflow failed, or the changelog section for the tag is missing | `.github/workflows/release.yml`, `gh run view` |
| Step 6: no skill in `details` | `skills/pmo-docs/SKILL.md` front matter invalid | `claude plugin validate .` |
| Step 9: `ImportError` for `yaml` | vendored PyYAML path broken | `skills/pmo-docs/scripts/_vendor/` |
| Step 11: the skill does not fire | `description` does not match the request, or a restart is missing | `SKILL.md` description |
| Step 11: files written before your yes | a real behaviour bug | `SKILL.md` rule 3, then re-run the `setup-needs-consent` eval |

Then share `$LOG` (or paste the failing step's output) with the agent, which fixes the README, the manifests or the skill and records the result in your `tmp/` notes.

Not covered here: running the skill inside other agents (Part 4 only checks that the zip works; see `dev/guides/agent-trial.md` for agent trials), Windows, and macOS. Agents not trialled there (Gemini CLI, Cursor, Copilot) stay "untested" in the README.
