# Track tasks, risks and other register entries

Use this guide for day-to-day project tracking: adding new entries, updating fields, closing tasks under the definition of done, handling date or owner changes, and checking overdue work. It keeps your registers valid and your views current.

**Prerequisites:** An initialised `pmo/` folder with at least one person in `pmo/registers/roster.yaml`. For register names, prefixes and format rules, see the [registers reference](../reference/registers.md).

## 1. Add a new entry

Ask your agent to log the entry with its key details (title, priority, owner, due date or severity):

```text
add a task: set up staging server, high priority, owner alice, due 2026-03-10
we have a risk: payment vendor may reply late, high probability, high impact, owner bob, mitigation ask two vendors
```

- If you omit a required fact (owner, due date, priority or mitigation), answer the agent's follow-up or leave it blank (`null`) to fill in later.
- To log an entry in an optional register (`requirements`, `tests`, `environments`, `permissions`, `facts`, `lessons`, `benefits`, `stakeholders`, `raci`, `vendors`, `questions`), ask for it directly; the agent copies the starter file on first use.
- If you are editing a register file by hand, append one YAML flow mapping on a single line using the next unused id padded to `project.id_width`, and wrap open text in double quotes:

```yaml
  - {id: T-015, title: "Set up staging server", priority: high, owner: alice, status: not-started, due: 2026-03-10, period: 2026-03}
```

> **Warning:** Never reuse, delete or renumber an existing id, and never renumber a task's or goal's `wbs` code once assigned. Close unneeded entries by setting `status: dropped` (or `closed`) instead.

## 2. Update an existing entry

To change fields on an existing entry, ask your agent (for example, `"mark T-015 in-progress"` or `"mark T-015 blocked: waiting on firewall rule"`), or update the single entry directly with `register.py`:

```sh
pmo/bin/pmo register set tasks T-015 status=in-progress
pmo/bin/pmo register set tasks T-015 status=blocked notes="Waiting on firewall rule"
```

- For `roster`, pass the person's `slug` instead of an id (`pmo/bin/pmo register set roster alice role="Lead architect"`).
- For `capacity`, pass `<period>/<person>` (`pmo/bin/pmo register set capacity 2026-03/alice leave_days=2`).
- To break work down, set `parent` on a subtask or sub-goal (`pmo/bin/pmo register set tasks T-015 parent=T-001`). Views list the child under its parent, marked `↳`.
- To record what a task waits for, set `depends_on` to task ids or `dependency` to `dependencies` ids (`pmo/bin/pmo register set tasks T-015 depends_on=T-012`). The task counts as blocked while any of them is open; a cycle in `depends_on` is a register error.
- To plan a start date on a task or milestone, set `start`; it must not be after `due`.
- To record money, set `approved`, `actual` or `committed` on the existing budget row instead of adding a row (`pmo/bin/pmo register set budget B-001 actual=1200`). Amounts are numbers; leave an unknown amount empty.
- If you are updating more than about ten entries at once (a bulk edit), review the full summary table the agent prints before confirming so no entry is changed silently.
- To propose entries from a short pasted message, paste it to the agent, review the table marked `origin: proposed`, and confirm only the entries you want written as `origin: stated`.

## 3. Close a task (definition of done)

When marking a task `done`, tell the agent that QA passed, or agree to record that it was not tested. Test links and the closing date follow the [definition of done](../../skills/pmo-docs/SKILL.md#definition-of-done).

To close a risk or resolve an issue instead, ask `"close R-001"` or `"resolve I-002"`; the agent sets the status and the register's closing date (`closed` or `resolved`) without deleting the entry.

## 4. Handle a date, owner or scope change

If a request moves a due date, changes an owner, shifts priority on committed work, or adds or drops a goal after the project charter is first finished, treat it as a scope change rather than a silent edit:

1. Ask the agent to draft a change request (`CR-`) recording the impact and requester.
2. Once approved, apply the register change and log the matching decision (`DEC-`) entry.

For the full procedure, see [Handle a change request](handle-a-change-request.md).

If the goal is part of initial baseline setup before the project charter is finished, add or adjust it directly without a change request.

## 5. Check what is overdue

To see overdue tasks, past-due actions, upcoming or late milestones, open issues, open risks, and vendor renewals or contract ends, ask your agent for `"overdue-report"` or run:

```sh
pmo/bin/pmo overdue
```

- To inspect lateness against a specific date, pass `--as-of YYYY-MM-DD`.
- To change the lookahead window for milestones and vendor dates, pass `--days N` (see `pmo/bin/pmo overdue --help` for options).
- To also list risks and issues that have been open a long time, set `project.overdue_after_days` in `pmo/config.yaml` (for example `30`).

## 6. Validate and render views

After any manual edit to a register (the agent runs this automatically), validate every register and regenerate the Markdown views:

```sh
pmo/bin/pmo render_views
```

## Verify the result

Run the read-only validation check and confirm no errors or stale views remain:

```sh
pmo/bin/pmo render_views --check
```

Expect `registers valid, views current` (exit `0`). If you updated registers that feed finished documents, check which finished documents are now stale with `pmo/bin/pmo docs_audit` before deciding whether to redraft them.

## Troubleshooting

- **Validation rejects a status word (for example `postponed` or `pending`):** Check the allowed values in [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) (`vocab`) and map it to a configured status (such as `not-started` with a new `due` date, `blocked` or `dropped`).
- **YAML parse error on a line you edited:** Quote any open-text value containing spaces, commas, colons, `#`, `?`, braces or brackets in double quotes by hand, on the line the error names. `register.py requote` only works on files that already parse.
- **Validation reports `duplicate id`:** Follow [Work with git and multiple writers](work-with-git.md) to resolve duplicates with `renumber.py`.
- **Credential validation error:** Remove the password, token, key or URL credential from the entry immediately and re-run `render_views`.

## Related

- Reference: [Registers reference](../reference/registers.md), [Scripts reference](../reference/scripts.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Next step: [Draft and finish a document](draft-and-finish-a-document.md), [Review open work with the team](review-open-work-with-the-team.md)
