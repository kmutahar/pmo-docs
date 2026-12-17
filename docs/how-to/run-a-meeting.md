# Run a meeting and record minutes

Use this guide to prepare an agenda from what is open, then turn your notes into recorded decisions, actions and minutes.

**Prerequisites:** An initialised `pmo/` folder with a `roster`, and the meeting date.

## 1. Draft the agenda

```text
draft the meeting agenda for 2026-03-20
```

Or from the terminal:

```sh
pmo/bin/pmo generate meeting-agenda --as-of 2026-03-20
```

The agenda lists decisions needed, open actions, overdue tasks and milestones, and high risks. The agent adds the purpose and attendees you give it. It states minutes per item only if you give the meeting length or the times.

## 2. Hand over your notes

After the meeting, paste your notes or point the agent at a transcript:

```text
write the minutes for the 2026-03-20 meeting from these notes: ...
```

The agent picks out decisions, actions (with owner and due date) and open questions, and asks you for any owner or date that is missing.

> **Warning:** Notes and transcripts go to your model provider. Remove passwords, keys and contact details first.

## 3. Confirm the entries

Check the proposed `MTG-`, `DEC-` and `ACT-` entries before you approve them. The agent records them first, then drafts the minutes from them.

To generate the minutes yourself once the meeting is recorded, use its id:

```sh
pmo/bin/pmo generate meeting-minutes --entry MTG-003 --as-of 2026-03-20
```

The file is `<date> - Meeting minutes <MTG-id>.md`. To find it with the scripts, pass the same title and date to `where`:

```sh
pmo/bin/pmo where meeting-minutes --title "Meeting minutes MTG-003" --as-of 2026-03-20
```

The agent then links the file in the meeting's `minutes_doc`. That changes the `meetings` register, so Finish may report the draft as behind; if that is the only change, finish it.

## 4. Review and finish

Fill in or correct the absentees, purpose, discussion summary and next meeting, then [finish the document](draft-and-finish-a-document.md#4-finish-the-document). If a decision changes committed scope, priority, owner or date, [handle it as a change request](handle-a-change-request.md).

## Verify the result

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo query --register actions --open
```

Expect `registers valid, views current`, and each new action listed with its owner and due date.

## Troubleshooting

- **`meeting-minutes` needs `--entry ID`:** Record the meeting first (step 3), then pass its `MTG-` id.
- **An action has no owner or date:** Give it to the agent, or leave it empty and keep it under open questions.
- **The decision log is now stale:** Ask the agent to redraft it.

## Related

- How-to: [Take tasks and decisions from chat exports](take-tasks-from-chat-exports.md), [Handle a change request](handle-a-change-request.md)
- Reference: [Registers reference](../reference/registers.md), [Scripts reference](../reference/scripts.md)
