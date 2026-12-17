# Close a project

Use this guide when a project is ending. It settles what is still open and produces the closure report, handover plan and lessons learned.

**Prerequisites:** An initialised `pmo/` folder with valid registers, and the people who can accept goals and take over open risks and issues.

## 1. List what still blocks closing

```sh
pmo/bin/pmo docs_audit --closing
```

The report counts open tasks, actions, changes and decisions, goals not accepted, open risks and issues with no `handed_to`, unfinished drafts and stale documents. Exit `1` means something is still open.

## 2. Settle each item

Ask your agent:

```text
close the project
```

It shows the counts and asks, group by group, whether each item is done, dropped or deferred. It changes no entry you did not answer for.

- **A finished task:** the [definition of done](../../skills/pmo-docs/SKILL.md#definition-of-done) applies.
- **A goal that was accepted:** give the name and date of the person who accepted it. Without them the goal stays not accepted.
- **A risk or issue that outlives the project:** name the role or team that takes it over. It is written to `handed_to`.

It also asks for what the registers do not hold: final milestone dates, final spend, vendor close-out, who is released, which environments stay and which schedules stop. Anything you do not give is written as `not recorded`.

## 3. Draft the closure report

The agent drafts `project-closure`. To generate it yourself:

```sh
pmo/bin/pmo generate project-closure --as-of 2026-03-15
```

A `note:` line names residual risks or issues that still have no `handed_to`.

## 4. Draft the handover plan and lessons learned

```text
draft the handover plan
draft the lessons learned
```

If the `lessons` register is empty, the agent offers to capture lessons first. Give it the custodian teams, runbooks, training and support model for the handover.

> **Warning:** Never put passwords or keys in a handover plan. Name who holds access, not the secret.

## 5. Finish the documents and record the stage

Sign-off lines stay blank for people to sign. Review each draft and [finish it](draft-and-finish-a-document.md#4-finish-the-document).

To mark the project closed, ask the agent to set `project.stage: closed` in `pmo/config.yaml`. It shows the change and waits for your yes.

## Verify the result

```sh
pmo/bin/pmo docs_audit --closing
```

Expect every count at `0` and exit `0`. Deferred items stay counted, and the exit stays `1` while any remain.

Settling items makes earlier finished documents stale. Ask the agent to reopen, refresh and finish each one under stale documents, and to finish each remaining draft. Then run the check again.

Three, six or twelve months later, ask for a `benefits review` to record whether the promised value arrived.

## Troubleshooting

- **A goal is still reported as not accepted:** The check needs `accepted_on` (record `accepted_by` with it). A goal marked `done` or `dropped` is not counted.
- **A risk is still reported after you handed it over:** Check that `handed_to` is filled on the entry itself.

## Related

- How-to: [Track tasks, risks and other register entries](track-tasks-and-risks.md), [Publish finished documents](publish-documents.md)
- Reference: [Scripts reference](../reference/scripts.md), [Document types reference](../reference/document-types.md#closing)
