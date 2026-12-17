# Handle a change request

Use this guide when the scope, priority, owner or date of committed work has to change. It records the request, drafts it for the person who decides, and applies their decision.

**Prerequisites:** An initialised `pmo/` folder with valid registers, and someone who can approve or reject the change.

## 1. Record the request

Ask your agent, saying who asked and what it affects:

```text
log a change request from Sam: move the staging server date to 2026-03-20, affects T-001
```

The agent adds a `CR-` entry to the `changes` register with `status: proposed`. If you only asked for the change itself ("move the date"), it says a change request is needed and asks before recording one.

## 2. Draft the request

```text
draft the change request for CR-001
```

Or generate it from the terminal:

```sh
pmo/bin/pmo generate change-request --entry CR-001 --as-of 2026-03-15
```

This writes `pmo/documents/2026-03-15 - Change request CR-001.md`. The header, `Change requested` and `Decision` come from the register. The agent fills the reason, impact, up to three options (one of them "do not change") and a recommendation.

## 3. Get the decision

> **Warning:** The agent never marks a request approved or rejected by itself. Give it the outcome only after the person who decides has decided.

Send the draft to that person yourself, then tell the agent:

```text
CR-001 was approved by Sam on 2026-03-16
```

The agent sets `status`, `decided_by` and `decided_on`, adds a `DEC-` entry with `related_change: CR-001`, applies the change to the registers and sets the request to `implemented`. A rejected request stays in the register and changes nothing else.

## 4. Finish the request and redraft what is now stale

The draft still shows the request as proposed. Ask your agent to refresh it so it shows the outcome, then to finish it. If you run the scripts yourself, pass the draft's title and date to `where` (`--title "Change request CR-001" --as-of 2026-03-15`). See [Finish the document](draft-and-finish-a-document.md#4-finish-the-document).

Then find the finished documents the change made out of date:

```sh
pmo/bin/pmo docs_audit
```

Ask your agent to redraft the ones listed under **Stale**.

## Verify the result

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo query --register changes --open
```

Expect `registers valid, views current`, and your request no longer in the open list once it is implemented or rejected.

## Troubleshooting

- **`change-request` needs `--entry ID`:** Record the request first (step 1), then pass its `CR-` id.
- **`generate` exits `3`:** The draft already exists. Ask your agent to refresh it; do not delete it.

## Related

- How-to: [Track tasks, risks and other register entries](track-tasks-and-risks.md), [Run a meeting and record minutes](run-a-meeting.md)
- Reference: [Registers reference](../reference/registers.md), [Document types reference](../reference/document-types.md#monitoring-and-controlling)
