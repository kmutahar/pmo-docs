# Document types reference

This page specifies all 61 built-in doc types grouped by `family` (the five PMI process group names, plus Product) and lists the 38 doc types backed by `generate.py`. Per-project timing, regeneration notes, staleness windows (`stale_days`) and publish flags are rendered into each project's `pmo/views/catalogue.md`; `generated_from` lists are printed by `where.py <type>`. Both come from [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) and `pmo/config.yaml`.

## Naming and period conventions

- **Filename tokens:** `{title}` (doc type title or `--title`), `{period}` (`YYYY-MM` or `YYYY-Www` with `--week`), `{date}` (`YYYY-MM-DD`, set with `--as-of`), `{subproject}` (when `per_subproject: true`, set with `--subproject ID`).
- **Weekly periods:** weeks begin on `project.week_start` and are named by the ISO week of the week's fourth day; a weekly report belongs to the month holding at least four of its seven days.
- **Generators:** `generate.py` pre-fills register-derived sections in the draft language (using the language's strings file when `languages.draft` is not `en`); the agent completes remaining prose placeholders and open questions.
- **Internal-only defaults:** `overdue-report` and `docs-audit-report` default to `publish: false` and `translations: []`; `client-questions` and `meeting-agenda` default to `publish: false` only.

## Initiating

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `discovery-notes` | Discovery notes | `{title}.md` | agent |
| `project-proposal` | Project proposal | `{title}.md` | agent |
| `feasibility-study` | Feasibility study | `{title}.md` | agent |
| `business-case` | Business case | `{title}.md` | agent |
| `benefits-management-plan` | Benefits management plan | `{title}.md` | generator |
| `project-charter` | Project charter | `{title}.md` | generator |

## Planning

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `stakeholder-plan` | Stakeholder plan | `{title}.md` | generator |
| `scope-wbs` | Scope and work breakdown | `{title}.md` | generator |
| `project-plan` | Project plan | `{period} - {title}.md` | generator |
| `roadmap` | Roadmap | `{title}.md` | generator |
| `weekly-plan` | Weekly plan | `{period} - {title}.md` | generator |
| `capacity-plan` | Capacity plan | `{period} - {title}.md` | generator |
| `quality-plan` | Quality plan | `{title}.md` | generator |
| `team-checklist` | Team checklist | `{period} - {title}.md` | generator |
| `risk-management-plan` | Risk management plan | `{title}.md` | generator |
| `scope-management-plan` | Scope management plan | `{title}.md` | agent |
| `requirements-management-plan` | Requirements management plan | `{title}.md` | agent |
| `schedule-management-plan` | Schedule management plan | `{title}.md` | generator |
| `cost-management-plan` | Cost management plan | `{title}.md` | generator |
| `resource-management-plan` | Resource management plan | `{title}.md` | agent |
| `communications-management-plan` | Communications management plan | `{title}.md` | generator |
| `procurement-management-plan` | Procurement management plan | `{title}.md` | agent |
| `change-management-plan` | Change management plan | `{title}.md` | generator |
| `configuration-management-plan` | Configuration management plan | `{title}.md` | agent |
| `statement-of-work` | Statement of work | `{title}.md` | generator |
| `product-description` | Product description | `{title}.md` | generator |
| `development-approach` | Development approach | `{title}.md` | agent |
| `stage-plan` | Stage plan | `{title}.md` | generator |
| `raci-matrix` | RACI matrix | `{title}.md` | generator |

`scope-wbs` carries a numbered WBS tree (goals, then their tasks and subtasks) and a WBS dictionary with one row per goal; the generator fills both from the `goals` and `tasks` registers.

`quality-plan` is generated from `requirements`, `tests`, `environments` and `goals` (the agent fills quality standards, review gates, test purposes and the definition of done); a requirement with no linked test is flagged.

`test-acceptance` (template v2) lists each test's `priority` in its `Test cases` table; a document on v1 gets warnings, not errors, for its template version and its old columns.

The ten management plans (`risk-` through `configuration-management-plan`) follow PMI names, share one section layout, link to the related delivery or governance documents instead of repeating their tables, and the risk, schedule, cost, communications and change plans quote config settings checked for staleness through `quoted_settings`.

`statement-of-work` scopes work for a named vendor (not a legal contract; links to a vendor through `budget.vendor` and may show `vendors.contract_ref`). `product-description` describes one deliverable (`goals` entry) per document. `development-approach` records whether delivery is predictive, adaptive or hybrid and its phase exit criteria. `stage-plan` follows PRINCE2 names; `generate.py` pre-fills its register tables for a `--milestone ID` or `--from YYYY-MM-DD --to YYYY-MM-DD` window.

## Executing

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `work-order` | Work order | `{title}.md` | generator |
| `client-questions` | Client questions | `{date} - {title}.md` | generator |
| `delivery-report` | Delivery report | `{period} - {title}.md` | generator |
| `release-notes` | Release notes | `{period} - {title}.md` | agent |
| `meeting-agenda` | Meeting agenda | `{date} - {title}.md` | generator |
| `go-live-plan` | Go-live plan | `{title}.md` | generator |
| `sprint-review` | Sprint review | `{period} - {title}.md` | generator |

`go-live-plan` pre-fills environments, milestones, open and blocking tasks, and smoke and acceptance tests from the registers; the agent completes the freeze window, go/no-go readiness checklist, cutover sequence, rollback criteria and launch communications. `sprint-review` pre-fills the period's completed and carried-over tasks, goal progress, and open issues and changes; the agent completes the increment demoed, stakeholder feedback and backlog updates.

`client-questions` is the numbered list of the `open` entries of the `questions` register (not sent yet), one section per topic; ask for everything to add the `sent` ones still unanswered. It is never reported stale. It is not published; send it yourself.

## Monitoring and Controlling

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `status-report` | Status report | `{period} - {title}.md` | generator |
| `stakeholder-update` | Stakeholder update | `{period} - {title}.md` | generator |
| `client-summary` | Client summary | `{period} - {title}.md` | generator |
| `budget-report` | Budget report | `{period} - {title}.md` | generator |
| `overdue-report` | Overdue report | `{period} - {title}.md` | agent |
| `change-request` | Change request | `{date} - {title}.md` | generator |
| `meeting-minutes` | Meeting minutes | `{date} - {title}.md` | generator |
| `decision-log` | Decision log | `{title}.md` | generator |
| `gate-review` | Gate review | `{title}.md` | generator |
| `exception-report` | Exception report | `{date} - {title}.md` | generator |
| `docs-audit-report` | Documentation audit | `{date} - {title}.md` | agent |

`status-report` (template version 3) ends its status tables with a `## Trend` section: one row per snapshot dated in the period (a weekly report looks back four weeks; a monthly one uses its month) with the task, risk, issue and action counts per status. With fewer than two snapshots it holds one `None` row.

`budget-report` shows baseline, approved, actual, committed, forecast and variance per budget row, with sums by category and period. Its RAG compares the forecast total with the approved total: green when not above, amber up to `project.rag_amber_budget_over_percent`% (default `10`) above, red beyond.

`gate-review` closes one stage (a `--milestone ID` or `--from`/`--to` window, as for `stage-plan`) and is also the end-stage report; `exception-report` raises a tolerance breach as of the report date. Both follow PRINCE2 names: `generate.py` fills the register figures and tables, the agent writes options and a recommendation, and the decision and signatures stay empty.

`overdue-report` includes vendor renewals and contract ends, and risks and issues open past the limit when `project.overdue_after_days` is set.

## Closing

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `retrospective` | Retrospective | `{period} - {title}.md` | generator |
| `project-closure` | Project closure | `{title}.md` | generator |
| `handover-plan` | Handover plan | `{title}.md` | generator |
| `lessons-learned` | Lessons learned | `{title}.md` | generator |
| `benefits-review` | Benefits review | `{title}.md` | generator |
| `acceptance-certificate` | Acceptance certificate | `{title}.md` | generator |

## Product

| Doc type | Title | Filename pattern | Made by |
| --- | --- | --- | --- |
| `functional-requirements` | Functional requirements | `{title}.md` | generator |
| `test-acceptance` | Test acceptance | `{period} - {title}.md` | generator |
| `defect-gap-report` | Defect and gap report | `{period} - {title}.md` | generator |
| `entity-lifecycle` | Entity lifecycle | `{title}.md` | agent |
| `api-reference` | API reference | `{title}.md` | agent |
| `integration-guide` | Integration guide | `{title}.md` | agent |
| `architecture-overview` | Architecture overview | `{title}.md` | agent |
| `user-guide` | User guide | `{title}.md` | agent |

Doc types that include `per_subproject: false` in the default config (ready to enable per sub-project): `release-notes`, `functional-requirements`, `api-reference`, `integration-guide`, `user-guide`.

## Generators

The 38 doc types with `generator: true` in [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml):

`acceptance-certificate`, `benefits-management-plan`, `benefits-review`, `budget-report`, `capacity-plan`, `change-request`, `client-questions`, `client-summary`, `decision-log`, `defect-gap-report`, `delivery-report`, `exception-report`, `functional-requirements`, `gate-review`, `go-live-plan`, `handover-plan`, `lessons-learned`, `meeting-agenda`, `meeting-minutes`, `product-description`, `project-charter`, `project-closure`, `project-plan`, `quality-plan`, `raci-matrix`, `retrospective`, `roadmap`, `scope-wbs`, `sprint-review`, `stage-plan`, `stakeholder-plan`, `stakeholder-update`, `statement-of-work`, `status-report`, `team-checklist`, `test-acceptance`, `weekly-plan`, `work-order`.

Set `doc_types.<type>.generator: null` in `pmo/config.yaml` to disable the generator for a doc type.

Example:

```sh
pmo/bin/pmo where status-report 2026-03 --hashes
pmo/bin/pmo generate status-report 2026-03
```

## Related

- How-to: [Draft and finish a document](../how-to/draft-and-finish-a-document.md), [Draft technical documents from code](../how-to/draft-technical-documents.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Sibling reference: [Configuration reference](configuration.md), [Scripts reference](scripts.md), [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml)
