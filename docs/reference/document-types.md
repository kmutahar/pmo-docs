# Document types reference

This page specifies all 41 built-in doc types grouped by lifecycle category and lists the 13 doc types backed by `generate.py`. Per-project timing, regeneration notes, staleness windows (`stale_days`), `generated_from` lists and publish flags are rendered into each project's `pmo/views/catalogue.md` from [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) and `pmo/config.yaml`.

## Naming and period conventions

- **Filename tokens:** `{title}` (doc type title or `--title`), `{period}` (`YYYY-MM` or `YYYY-Www` with `--week`), `{date}` (`YYYY-MM-DD`, set with `--as-of`), `{subproject}` (when `per_subproject: true`, set with `--subproject ID`).
- **Weekly periods:** weeks begin on `project.week_start` and are named by the ISO week of the week's fourth day; a weekly report belongs to the month holding at least four of its seven days.
- **Generators:** `generate.py` writes English only (`languages.draft: en`) and pre-fills register-derived sections; the agent completes remaining prose placeholders and open questions.
- **Internal-only defaults:** `overdue-report` and `docs-audit-report` default to `publish: false` and `translations: []`; `client-questions` and `meeting-agenda` default to `publish: false` only.

## Pre-project (4)

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `discovery-notes` | Discovery notes | `{title}.md` | agent |
| `project-proposal` | Project proposal | `{title}.md` | agent |
| `feasibility-study` | Feasibility study | `{title}.md` | agent |
| `business-case` | Business case | `{title}.md` | agent |

## Planning (10)

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `project-charter` | Project charter | `{title}.md` | agent |
| `stakeholder-plan` | Stakeholder plan | `{title}.md` | generator |
| `scope-wbs` | Scope and work breakdown | `{title}.md` | generator |
| `work-order` | Work order | `{title}.md` | generator |
| `project-plan` | Project plan | `{period} - {title}.md` | generator |
| `roadmap` | Roadmap | `{title}.md` | agent |
| `weekly-plan` | Weekly plan | `{period} - {title}.md` | agent |
| `capacity-plan` | Capacity plan | `{period} - {title}.md` | agent |
| `quality-plan` | Quality plan | `{title}.md` | agent |
| `team-checklist` | Team checklist | `{period} - {title}.md` | generator |

`scope-wbs` carries a numbered WBS tree (goals, then their tasks and subtasks) and a WBS dictionary with one row per goal; the generator fills both from the `goals` and `tasks` registers.

`quality-plan` is drafted from `requirements`, `tests`, `environments` and `goals`; a requirement with no linked test is flagged.

## Status and delivery (9)

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `status-report` | Status report | `{period} - {title}.md` | generator |
| `stakeholder-update` | Stakeholder update | `{period} - {title}.md` | agent |
| `client-summary` | Client summary | `{period} - {title}.md` | agent |
| `client-questions` | Client questions | `{date} - {title}.md` | agent |
| `delivery-report` | Delivery report | `{period} - {title}.md` | generator |
| `budget-report` | Budget report | `{period} - {title}.md` | generator |
| `release-notes` | Release notes | `{period} - {title}.md` | agent |
| `overdue-report` | Overdue report | `{period} - {title}.md` | agent |
| `retrospective` | Retrospective | `{period} - {title}.md` | agent |

`budget-report` shows baseline, approved, actual, committed, forecast and variance per budget row, with sums by category and period. Its RAG compares the forecast total with the approved total: green when not above, amber up to `project.rag_budget_over_percent`% (default `10`) above, red beyond.

`client-questions` is the numbered list of the `open` entries of the `questions` register (not sent yet), one section per topic; ask for everything to add the `sent` ones still unanswered. It is never reported stale. It is not published; send it yourself.

`overdue-report` includes vendor renewals and contract ends, and risks and issues open past the limit when `project.overdue_after_days` is set.

## Governance and closing (10)

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `change-request` | Change request | `{date} - {title}.md` | agent |
| `meeting-agenda` | Meeting agenda | `{date} - {title}.md` | agent |
| `meeting-minutes` | Meeting minutes | `{date} - {title}.md` | agent |
| `decision-log` | Decision log | `{title}.md` | generator |
| `raci-matrix` | RACI matrix | `{title}.md` | generator |
| `project-closure` | Project closure | `{title}.md` | agent |
| `handover-plan` | Handover plan | `{title}.md` | agent |
| `lessons-learned` | Lessons learned | `{title}.md` | generator |
| `benefits-review` | Benefits review | `{title}.md` | generator |
| `docs-audit-report` | Documentation audit | `{date} - {title}.md` | agent |

## Technical (8)

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `functional-requirements` | Functional requirements | `{title}.md` | agent |
| `test-acceptance` | Test acceptance | `{period} - {title}.md` | agent |
| `defect-gap-report` | Defect and gap report | `{period} - {title}.md` | generator |
| `entity-lifecycle` | Entity lifecycle | `{title}.md` | agent |
| `api-reference` | API reference | `{title}.md` | agent |
| `integration-guide` | Integration guide | `{title}.md` | agent |
| `architecture-overview` | Architecture overview | `{title}.md` | agent |
| `user-guide` | User guide | `{title}.md` | agent |

Doc types that include `per_subproject: false` in the default config (ready to enable per sub-project): `release-notes`, `functional-requirements`, `api-reference`, `integration-guide`, `user-guide`.

## Generators (13)

The 13 doc types with `generator: true` in [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml):

`benefits-review`, `budget-report`, `decision-log`, `defect-gap-report`, `delivery-report`, `lessons-learned`, `project-plan`, `raci-matrix`, `scope-wbs`, `stakeholder-plan`, `status-report`, `team-checklist`, `work-order`.

Set `doc_types.<type>.generator: null` in `pmo/config.yaml` to disable the generator for a doc type.

Example:

```sh
pmo/bin/pmo where status-report 2026-03 --hashes
pmo/bin/pmo generate status-report 2026-03
```

## Related

- How-to: [How to draft and finish a document](../how-to/draft-and-finish-a-document.md), [How to draft technical documents from code](../how-to/draft-technical-documents.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Sibling reference: [Configuration reference](configuration.md), [Scripts reference](scripts.md), [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml)
