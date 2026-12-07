# How to work with git and multiple writers

Use this guide to enforce valid registers and current views in pre-commit hooks or CI, ask the agent to commit `pmo/` changes safely, and resolve merge conflicts or duplicate ids when two or more people update the project concurrently.

**Prerequisites:** A git repository containing an initialised `pmo/` folder and `pmo/bin/pmo` committed to git. For what belongs in git, see the [project folder reference](../reference/project-folder.md).

## 1. Check registers in a pre-commit hook

`pmo-docs` installs no git hooks automatically. Add a local hook (`.git/hooks/pre-commit`) or a shared tracked hook (for example `.githooks/pre-commit`, enabled per clone with `git config core.hooksPath .githooks`):

```sh
#!/bin/sh
ROOT="$(git rev-parse --show-toplevel)"
"$ROOT/pmo/bin/pmo" render_views --check || {
  echo "pmo: fix the registers, or run pmo/bin/pmo render_views, then commit again" >&2
  exit 1
}
```

Make the hook executable (`chmod +x`). The launcher locates the installed skill automatically, writes nothing, stages nothing, and exits `1` when any register is invalid or any view is stale.

## 2. Check registers in GitHub Actions CI

Add `.github/workflows/pmo-check.yml` to run the same check on pushes and pull requests touching `pmo/**`. Pin `ref` to the full commit SHA of the `pmo-docs` release tag you use (`git rev-parse v<version>`):

```yaml
name: pmo check
on:
  push: { paths: ["pmo/**"] }
  pull_request: { paths: ["pmo/**"] }
permissions: { contents: read }
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/checkout@v7
        with:
          repository: kmutahar/pmo-docs
          ref: <full commit sha of the release tag>
          path: .pmo-docs
      - run: pmo/bin/pmo render_views --check
        env: { PMO_DOCS_SKILL: .pmo-docs/skills/pmo-docs }
```

## 3. Commit `pmo/` changes

The agent never stages, commits, resets or pushes unless you explicitly ask in the conversation.

- **Commit yourself:** stage registers together with the rendered views under `pmo/views/`, and commit finished documents separately if you prefer clean history.
- **Ask the agent to commit:** say `"commit the pmo changes"`. The agent runs `git status -sb`, proposes commit groups (typically registers + views, then each document), waits for your confirmation, and stages named paths one by one without touching unrelated staged files or passing `--no-verify`. It never pushes unless you ask specifically to push.

## 4. Resolve merge conflicts with multiple writers

When two people edit `pmo/` on parallel branches, resolve each file type differently:

- **Register files (`pmo/registers/*.yaml`):**
  1. If both sides appended new entries, keep both lines and remove the `<<<<<<<` / `=======` / `>>>>>>>` conflict markers.
  2. If both sides edited the same entry, pick the intended version (or merge the fields) before removing the conflict markers.
  3. Run `pmo/bin/pmo render_views` to check for duplicate ids or validation errors.
- **Views (`pmo/views/*.md`):** never merge views by hand. Run `pmo/bin/pmo render_views` after resolving the registers; views are deterministic.
- **Drafts (`pmo/documents/*.md` with `status: draft`):** merge the Markdown by hand, then run `pmo/bin/pmo structure_check "<file>"`.
- **Finished documents:** never merge two finished revisions together; keep one and turn the other into a new draft if changes still need to be incorporated.

## 5. Fix duplicate ids after a merge (`renumber.py`)

If two teammates added new entries on separate branches and got the same id (for example two `T-015` entries), `render_views` reports `duplicate id T-015` and points you to `renumber.py`.

1. Preview the renumbering without modifying files:
   ```sh
   pmo/bin/pmo renumber
   ```
2. Inspect which copy keeps the original id (by default the first in file order), which copy receives the next free id, and every reference across registers and documents that mentions the duplicated id.

> **Warning:** People or external tickets may already cite one of the duplicate ids. Check the `keeps` and `gets` lines carefully before applying; pass `--line FILE:N` if the later entry should keep the original id instead.

3. Apply the renumbering and update confirmed references and views (add any `--rewrite FILE:N=NEW-ID` and `--keep FILE:N=OLD-ID` flags the dry run printed):
   ```sh
   pmo/bin/pmo renumber --apply
   ```

## Verify the result

Confirm registers, views and documents are clean and no conflict markers or duplicate ids remain:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo structure_check
git status -sb
```

Expect `registers valid, views current` (exit `0`), `0 file(s) with structure errors` (exit `0`), and no `pmo/.me` or `pmo/inbox/*` files appearing in `git status -sb`.

## Troubleshooting

- **`render_views` reports `merge conflict markers`:** Search `pmo/registers/` for `<<<<<<<`, resolve the conflict, and re-run `pmo/bin/pmo render_views`.
- **`renumber --apply` exits `2` with unconfirmed references:** The dry run found references in documents or other registers mentioning the duplicated id. Re-run with the explicit `--rewrite FILE:N=NEW-ID` or `--keep FILE:N=OLD-ID` flags shown in the dry run (one flag per duplicated id on a line).
- **Pre-commit hook fails with `pmo-docs not found`:** Set `PMO_DOCS_SKILL=/path/to/skills/pmo-docs` in your shell environment, or verify the skill is installed in one of the launcher lookup paths listed in [`conventions.md`](../../skills/pmo-docs/references/conventions.md).
- **Draft warning says another teammate is the `editor`:** Coordinate with that teammate before confirming; `editor` is a warning prompt, not a lock.

## Related

- Reference: [Project folder reference](../reference/project-folder.md), [Scripts reference](../reference/scripts.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md), [About safety, consent and data](../explanation/safety-and-data.md)
- Next step: [How to publish finished documents](publish-documents.md)
