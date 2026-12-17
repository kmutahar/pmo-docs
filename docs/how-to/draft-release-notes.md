# Draft release notes from git history

Use this guide to turn the commits of one period into release notes a reader outside the team can understand. The agent writes a draft only.

**Prerequisites:** An initialised `pmo/` folder, a git repository with commits, and an agent. There is no script that writes release notes. Release notes cannot be [scheduled](schedule-a-recipe.md).

## 1. Choose the range

```text
release-notes
release-notes --period 2026-03
release-notes --since v1.2.0 --until v1.3.0
release-notes --repo ../acme-web
```

Without `--since`, the range starts where the last release notes for the same repository ended (`covers_to` in their front matter), or at the first commit of the month if there are none. `--until` defaults to `HEAD`.

> **Warning:** With `--repo`, the agent asks before each git command in the other repository. Check that each one only reads.

## 2. Check how commits are sorted

| Commit subject | Section |
|---|---|
| `feat` | New |
| `fix` | Fixed |
| `!` after the type, or `BREAKING CHANGE` | Breaking changes |
| `chore`, `ci`, `test`, `build`, `style`, `refactor`, `docs` | Internal |
| anything else | Improved |

A task is linked only when the commit subject names its id. Matches by title are listed under open questions for you to decide.

## 3. Review the draft

Find it under `pmo/documents/`. To see its exact path:

```sh
pmo/bin/pmo where release-notes 2026-03
```

With `--repo`, add `--title "Release notes - acme-web"` (the folder name) here and at Finish. The file is then `2026-03 - Release notes - acme-web.md`.

Check each rewritten line against the commit, and say what readers must do for each breaking change. The agent also lists documents the changes may affect, marked "proposed".

## 4. Finish

[Finish the document](draft-and-finish-a-document.md#4-finish-the-document). To share it, [publish it](publish-documents.md).

## Verify the result

```sh
pmo/bin/pmo structure_check "pmo/documents/2026-03 - Release notes.md"
```

Expect `0 file(s) with structure errors`, and `covers_from` and `covers_to` holding full commit ids.

## Troubleshooting

- **Changes are missing or repeated:** Pass `--since` and `--until` yourself.
- **The draft already exists:** Ask the agent to refresh it; do not delete it.
- **A task's status did not change:** Commits never change task statuses. Update the task yourself.

## Related

- How-to: [Draft and finish a document](draft-and-finish-a-document.md)
- Reference: [Scripts and recipes reference](../reference/scripts.md#named-recipes)
