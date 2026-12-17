# Publish finished documents

Use this guide to copy finished documents from `pmo/documents/` to a folder inside your project (`folder` mode) or to another local git repository (`repo` mode) without modifying the source documents or pushing anything automatically.

**Prerequisites:** At least one finished document (`status: finished`) that passes `structure_check.py`. For all `publish` config keys and modes, see the [configuration reference](../reference/configuration.md#publish).

## 1. Configure the publish target

Set `publish` in `pmo/config.yaml` to match where published copies should land:

- **To publish inside the same repository (`folder` mode):**
  ```yaml
  publish:
    mode: folder
    path: published-docs
  ```
- **To publish to another local git repository (`repo` mode):**
  ```yaml
  publish:
    mode: repo
    path: ../company-docs-repo
    url: https://docs.example.com/acme
  ```
- **Optional organisation:** add `publish.layout` to route specific doc types into subfolders (for example `decision-log: governance`, or `status-report: "reports/{period}"` to group by the document's front matter `period`; a document without `period` under a `{period}` layout stops the run with exit `2`), or `publish.name_prefix_by_lang` to prefix published filenames by language (for example `en: "EN - "`).
- **Exclude internal doc types:** set `doc_types.<type>.publish: false` (already the default for `overdue-report`, `docs-audit-report`, `client-questions` and `meeting-agenda`).

Validate the updated config with `pmo/bin/pmo render_views --check`.

## 2. Preview candidates (dry run)

- **In Claude Code (plugin install):** run `/pmo-docs:publish`.
- **In other agents or from the terminal:** ask your agent to `"publish finished documents"`, or run:
  ```sh
  pmo/bin/pmo publish
  ```

The dry run writes nothing and classifies every finished document:

- `new`: not yet at the target; ready to copy.
- `unchanged`: identical copy already exists at the target; skipped.
- `conflict`: target file exists with different content; skipped unless explicitly approved with `--overwrite <REL>`.
- `stale`: a register in `generated_from` changed after Finish; skipped unless redrafted or explicitly approved with `--include <REL>`.
- `invalid`: failed `structure_check.py`; never copied until fixed (`pmo/bin/pmo publish --only invalid` lists only invalid files).

## 3. Resolve conflicts, stale files or invalid documents

- **For `invalid`:** run `pmo/bin/pmo structure_check "<path>"`, fix the errors, re-finish the document, and re-run the dry run.
- **For `conflict`:** compare the source document against the target file. Only approve `--overwrite <REL>` if you want the new copy to replace the target.
- **For `stale`:** decide whether to refresh and re-finish the document first (recommended) or publish the existing snapshot as-is with `--include <REL>`. A `stale, conflict` file needs both `--include` and `--overwrite`.

## 4. Confirm and copy

> **Warning:** `--apply` writes to `publish.path` (and with `--overwrite` replaces existing target files). Review the exact file list and `target:` folder before confirming.

Confirm the final list with your agent, or run:

```sh
pmo/bin/pmo publish --apply
```

Add `--overwrite <REL>` or `--include <REL>` only for the specific files you reviewed in step 3.

## 5. Commit the published copies

- **In `folder` mode:** the files are inside your project. Review `git status -sb` and commit them when ready (see [Work with git and multiple writers](work-with-git.md)).
- **In `repo` mode:** `publish.py` only copies files. When using an agent, it runs `git -C <path> status --short`, warns about any unrelated pre-existing changes, and asks a **second** explicit yes/no before committing only the copied files (`git -C <path> add -- <paths>` and `commit`). It never pushes; push manually when ready:
  ```sh
  git -C ../company-docs-repo push
  ```

## Verify the result

Re-run the dry run to confirm every intended document is now synced:

```sh
pmo/bin/pmo publish
```

Expect every published document to report `unchanged` (exit `0`), no `new:`, `conflict:`, `stale:` or `invalid:` lines you did not expect, and (in `repo` mode) `git -C <path> status -sb` clean for the copied files.

## Troubleshooting

- **`publish` prints mode is `none`:** Add `publish.mode` (`folder` or `repo`) and `publish.path` to `pmo/config.yaml`.
- **`publish` exits `2` on the target (the message names `publish.path` or a repo folder):** In `folder` mode, `publish.path` must stay inside the project root and must not be or contain `paths.documents`. In `repo` mode, it must exist, be the top level of a git repository and not be the project repository itself.
- **Drafts do not appear in the publish list:** Only documents with `status: finished` are eligible. Finish the draft first (see [Draft and finish a document](draft-and-finish-a-document.md)).

## Related

- Reference: [Configuration reference](../reference/configuration.md#publish), [Scripts reference](../reference/scripts.md)
- Explanation: [About safety, consent and data](../explanation/safety-and-data.md)
- Next step: [Draft and finish a document](draft-and-finish-a-document.md), [Work with git and multiple writers](work-with-git.md)
