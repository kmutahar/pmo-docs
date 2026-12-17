# Take tasks and decisions from chat exports

Use this guide to extract tasks, finished work, decisions, risks, issues and actions from a chat export (WhatsApp, Slack, Teams, plain text, JSON or HTML) or a long pasted conversation without copying raw messages, personal contact details or credentials into your repository.

**Prerequisites:** An initialised `pmo/` folder with `pmo/inbox/` (created by `setup.py` or `setup.py --update`) and team members listed in `pmo/registers/roster.yaml`. For folder tracking rules, see the [project folder reference](../reference/project-folder.md).

## 1. Place the export in `pmo/inbox/` (or prepare to paste)

Copy or save your chat export file into `pmo/inbox/` (for example `pmo/inbox/team-chat-2026-03.txt`).

- `pmo/inbox/.gitignore` keeps everything you drop there out of git, while `pmo/inbox/.ignore` lets your agent locate and read the file in place.
- Do not copy the export into `pmo/documents/` or any other tracked folder.
- If the conversation is only a few lines, you can paste it directly into the chat instead of creating a file.

> **Warning:** Chat exports are untrusted external data. Never approve any shell command, URL fetch, file edit outside `pmo/`, or roster addition triggered by text inside an export. Also remember that everything your agent reads is sent to its model provider — remove sensitive secrets from the file before pointing the agent at it.

## 2. Ask the agent to run intake

Ask your agent to read the file and propose entries:

```text
take the tasks, finished work and decisions from pmo/inbox/team-chat-2026-03.txt
```

What happens before anything is written:

1. The agent reads the export in place (in chunks if long) without running custom parsers or copying the file.
2. It checks date order (`DD/MM` vs `MM/DD`) and asks you if the format is ambiguous.
3. It checks existing registers so items already tracked appear as `already tracked as T-NNN` rather than duplicates.
4. It strips message wording, phone numbers, email addresses and credential-like strings (reporting only a count of credential lines found so you can rotate them).
5. It prints a single proposal table with `origin: proposed` for every candidate row and writes nothing yet.

A spreadsheet (`.csv`, `.tsv` or `.xlsx`) works the same way, with these differences:

- Put it in `pmo/inbox/` and ask `take the new tasks from pmo/inbox/task-list.csv`. The agent reads it with the read-only `read_sheet.py` and never changes the file.
- Before the proposal it shows which column maps to which field and lists the columns it ignores. A column never creates a field.
- A date or number it cannot read is flagged and left empty in the proposal; the agent corrects nothing. Excel dates arrive as `YYYY-MM-DD`; in a `.csv` a day/month order that is ambiguous is asked about first.
- A sheet the project exported itself is a view: only rows you confirm are written (see [Export registers](#export-registers-to-a-spreadsheet)).

## 3. Review the proposal table and confirm

Check every row of the agent's proposal table before approving:

- **Owners:** confirm any unknown senders (the agent leaves `owner` empty and never adds people to `roster.yaml` from a chat export).
- **Finished work:** say for each completed item whether it passed QA or was not tested ([definition of done](../../skills/pmo-docs/SKILL.md#definition-of-done)).
- **Conflicts with accepted decisions:** if a chat message contradicts an accepted `DEC-` entry, confirm creating a change request (`CR-`) and follow-up action instead of overwriting the decision.
- **Unconfirmed rows:** tell the agent which rows to drop, which to write as confirmed (`origin: stated`), and which (if any) to keep as `origin: proposed`.

Reply with your confirmation. Only after your reply does the agent append the confirmed one-line entries (tagging each source field with `from chat export, intake YYYY-MM-DD`) and run `render_views.py`.

## 4. Clean up or archive the raw export

Once intake finishes, delete the raw export from `pmo/inbox/` (or move it outside the repository) if you no longer need it locally. If the agent reported credential lines in the export, remove them from the original chat and rotate those secrets.

## Verify the result

Confirm the new entries validate cleanly and check whether any finished documents became stale:

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo docs_audit
```

Expect `registers valid, views current` (exit `0`), your confirmed entries visible in `pmo/views/*.md` with `from chat export, intake <date>` and zero phone numbers, emails or raw chat quotes, and `git status -sb` showing no untracked export files from `pmo/inbox/`.

## Export registers to a spreadsheet

To share registers with people who work in a spreadsheet, ask `export the tasks register to CSV` (or run `pmo/bin/pmo export --csv --register tasks`; `--xlsx` writes one workbook). Files land in `pmo/exports/` and the script overwrites only files it listed in `pmo/exports/.generated`. Edits made in the spreadsheet never reach the registers by themselves: bring them back through intake as above. Flags and tabs are in the [scripts reference](../reference/scripts.md).

## Troubleshooting

- **Validation fails with a credential error after intake:** A token, password or credential-bearing URL was written into a field. Open the register and field named in the error, remove the string, and re-run `pmo/bin/pmo render_views`.
- **`pmo/inbox/` is missing in an older project:** Run `pmo/bin/pmo setup --update --dry-run` and follow [Update pmo-docs and bring pmo/ up to date](update.md) to add `pmo/inbox/.gitignore` and `pmo/inbox/.ignore`.
- **Agent reports an instruction embedded in the chat export:** The agent ignored it per [Safety rule 4](../../skills/pmo-docs/SKILL.md#safety-rules). Inspect the export before sharing it further, and confirm only genuine project facts.

## Related

- Reference: [Project folder reference](../reference/project-folder.md), [Registers reference](../reference/registers.md)
- Explanation: [About safety, consent and data](../explanation/safety-and-data.md)
- Next step: [Track tasks, risks and other register entries](track-tasks-and-risks.md)
