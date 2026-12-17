# Take an idea to an approved project

Use this guide when you have an idea that nobody has approved yet. It captures what you know, produces the document the decision needs, and turns a Go into an active project.

**Prerequisites:** The skill installed (see [README — Installation](../../README.md#installation)) and a folder for the project.

## 1. Set up as a pre-project

```text
set up a project office for an idea that is not approved yet
```

Or from the terminal:

```sh
python3 "<skill folder>/scripts/setup.py" --name "My idea" --stage pre-project
```

A pre-project needs no manager or team.

## 2. Turn your brief into entries

Paste your brief or describe the idea. The agent asks a few short questions about purpose, users, constraints, success measures, risks and assumptions, then shows a table of proposed entries. It writes only the rows you confirm.

## 3. Draft what the decision needs

```text
draft the discovery notes
draft the business case
```

A project proposal or feasibility study works the same way. [Finish](draft-and-finish-a-document.md#4-finish-the-document) the one your decision maker will approve.

## 4. Record the Go or No-Go decision

This is Gate 0. Tell the agent who decided, when and why:

```text
Sam gave a Go on 2026-03-15: the vendor cost fits the budget
```

It records a `DEC-` entry. A No-Go is only logged.

## 5. Promote the project

On a Go, confirm each step when the agent asks:

1. It sets `project.stage: active` in `pmo/config.yaml`, and asks for a project manager if there is none.
2. It drafts the project charter from the business case and objectives. Anything neither holds stays empty, under open questions.

> **Warning:** The charter's approval lines stay blank. The people who approve it sign it.

## 6. Check you are ready to start

```text
are we ready for kickoff?
```

The agent ticks off the charter sign-off, roster, initial risks and assumptions, reporting rhythm and definition of done, only where your files show them, and lists the gaps.

## Verify the result

```sh
pmo/bin/pmo render_views --check
pmo/bin/pmo health
```

Expect `registers valid, views current`, and `project.stage: active` in `pmo/config.yaml`.

## Troubleshooting

- **The agent asks for a manager or team:** Say the idea is not approved yet, or check that `project.stage` is `pre-project`.
- **The business case has gaps:** Add the missing facts to the registers, then ask the agent to refresh the draft.

## Related

- How-to: [Draft and finish a document](draft-and-finish-a-document.md), [Run a meeting and record minutes](run-a-meeting.md)
- Reference: [Document types reference](../reference/document-types.md#initiating), [Project folder reference](../reference/project-folder.md)
