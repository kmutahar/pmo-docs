# Check project health before a status meeting

Use this guide to answer "where do we stand?" quickly, without drafting a document. Nothing here writes to your project.

**Prerequisites:** An initialised `pmo/` folder with valid registers.

## 1. Get the one-screen summary

```sh
pmo/bin/pmo health
```

```text
RAG: red (top-priority task T-001 is overdue)
Tasks: 3 open, 1 overdue, 2 blocked
Actions: 1 open, 1 overdue
Milestones: 2 open, 0 overdue
Issues open: 3, risks open: 1
```

It also counts every register and lists stale documents. Add `--as-of YYYY-MM-DD` to judge lateness against another date.

## 2. Answer the follow-up questions

Ask your agent in plain words ("what is Alice working on?"), or filter the registers yourself:

```sh
pmo/bin/pmo query --register tasks --owner alice --open
pmo/bin/pmo query --register tasks --blocked
pmo/bin/pmo query --all --overdue
```

Filters combine: an entry must match all of them. Run `pmo/bin/pmo query --help` for the full list.

For a full list of what is late and what is coming up, see [Check what is overdue](track-tasks-and-risks.md#5-check-what-is-overdue).

## 3. Compare several projects

If you run more than one project, name each folder:

```sh
pmo/bin/pmo portfolio --projects ../project-a ../project-b
```

The table shows each project's stage, RAG, overdue tasks, open high or critical risks, next milestone and stale documents. It reads only the folders you name. Your agent asks before running it, because it reads outside the current project.

## Verify the result

Check that the registers the answers came from are valid:

```sh
pmo/bin/pmo render_views --check
```

Expect `registers valid, views current`.

## Troubleshooting

- **A filter is refused:** That register has no such field. Use `--all` to skip registers without it.
- **`portfolio` exits `2`:** One folder has no `pmo/config.yaml`, or its config or a register is invalid.
- **The numbers look old:** `health` reads the registers as they are. Update the entries first.

## Related

- How-to: [Track tasks, risks and other register entries](track-tasks-and-risks.md), [Review open work with the team](review-open-work-with-the-team.md)
- Reference: [Scripts reference](../reference/scripts.md)
