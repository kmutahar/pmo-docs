# Registers reference

This page specifies all 27 built-in registers in `pmo-docs`: their filenames, id prefixes, whether they are created at setup or on first use, and what each holds. Per-register field lists, vocabulary names, date fields, reference targets and defaults are owned by [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml).

## Format and validation rules

- **Location:** `paths.registers` (default `pmo/registers/<name>.yaml`).
- **Structure:** each file holds a single top-level YAML list named after the register. Each entry is one line written as a YAML flow mapping (`- { id: T-001, ... }`). Multi-line entries fail validation.
- **Quoting:** open-text fields (`title`, `text`, `note`, `notes`, `description`, `context`, `decision`, `summary`, `question`, `label`, `name`, and any value containing spaces, commas, colons, `#`, braces or brackets) use double quotes. Ids, slugs, dates and statuses remain unquoted.
- **Ids:** `<prefix>-<number>` zero-padded to at least `project.id_width` digits (ASCII digits `0`–`9` only; `roster` and `capacity` have no id). Duplicate ids and unpadded/mismatched ids fail validation.
- **Dates and months:** `YYYY-MM-DD` (no time component) and `YYYY-MM`, using ASCII digits `0`–`9`.
- **Numbers:** fields listed in a register's `numbers` (budget amounts and `rate`, vendor `value`, task `estimate_days`) must be numbers when set; `estimate_days` must also be above 0.
- **Fields:** a field not in the register's `fields` list fails validation, except fields starting `x_`.
- **References:** an `owner` not in the roster, a reference to a missing id, a task `team` not in `teams`, or a `depends_on` cycle fails validation.
- **Start dates:** a task's or milestone's `start` must not be after its `due`.
- **Parents:** `parent` on a task or goal names another entry of the same register; an unknown id or a cycle fails validation.
- **WBS:** a `wbs` number is unique across tasks and goals.
- **Currency:** a foreign `currency` needs an [exchange rate](configuration.md#project).
- **Origin:** every register accepts an optional `origin` field (`stated` or `proposed`).
- **Tags:** every register with an `id` (all but `roster` and `capacity`) accepts an optional `tags` field: a list of unique lowercase words matching `[a-z0-9][a-z0-9-]*`. The view hides the `tags` column until an entry uses it.
- **Sub-project:** `tasks`, `issues` and `requirements` accept an optional `subproject` field, one of the ids under [`subprojects`](configuration.md#subprojects) in the config; any value fails validation while `subprojects` is empty. The view hides the column until an entry uses it; the tasks view then adds a `## By sub-project` table.
- **No credentials:** any value matching a credential pattern (password, token, key, or URL with credentials) fails validation; the error names the entry and field without printing the value.
- **Merge conflict markers:** leftover git conflict markers fail validation before YAML parsing.
- **Views:** `render_views.py` writes one read-only Markdown view per existing register to `paths.views/<name>.md`.
  - The tasks and goals views list a child under its parent, marked `↳`; the tasks view shows a `start` or `related_change` column only when a task has one.
  - The budget view hides cost columns no row uses and, when `project.currency` is set, ends with a total row in that currency (cancelled rows left out).
  - When `risks` has both `probability` and `impact` fields, the risks view adds a view-only `rating` column after `impact` (`Critical`, `High`, `Medium`, `Low` from `(pos(probability) + 1) * (pos(impact) + 1) / (n * n)` across `vocab.risk_level`: `1`, `>= 0.5`, `>= 0.3`, else `Low`; `not set` when missing or unknown) and orders open risks first (highest score first, `not set` after rated ones, oldest `raised` with missing last, then id) followed by closed risks (`registers.risks.closed`) by id.

Example entry (`pmo/registers/tasks.yaml`):

```yaml
tasks:
  - {id: T-001, title: "Set up staging server", priority: high, owner: alice, status: in-progress, due: 2026-03-10, period: 2026-03}
```

## Core registers

Created as empty starter files by `setup.py` from `assets/starter/registers/`.

| Register | File | Prefix | Holds |
| --- | --- | --- | --- |
| `tasks` | `tasks.yaml` | `T` | Actionable work entries with urgency `priority`, optional `goal`, `parent` task and `wbs` number, `depends_on` (task ids it waits for), `dependency` (`dependencies` ids it waits for), `owner`, status, optional `start`, `due`, `done_on`, optional `estimate_days` (effort in working days, a number above 0; the view hides the column until a task has one), linked `tests` and optional `related_change` (the change request that led to the task). |
| `goals` | `goals.yaml` | `GL` | Project outputs with an optional `parent` goal and `wbs` number, acceptance criteria, sign-off fields (`accepted_by`, `accepted_on`) and goal dependencies. |
| `milestones` | `milestones.yaml` | `M` | Target checkpoints with optional `start` and due dates, exit criteria and milestone dependencies. |
| `risks` | `risks.yaml` | `R` | Potential problems with probability, impact, mitigation plan and optional closing `handed_to` target. |
| `issues` | `issues.yaml` | `I` | Active problems with severity, resolution dates, related tasks, optional `related_risk` (the risk that happened) and optional closing `handed_to` target. |
| `assumptions` | `assumptions.yaml` | `A` | Unverified premises with an owner and `validate_by` date. |
| `dependencies` | `dependencies.yaml` | `D` | External or cross-team dependencies (`type`, `from`, `to`, status). |
| `decisions` | `decisions.yaml` | `DEC` | Recorded decisions with context, options, consequences, decision maker, date, superseding links and optional `related_change` (the change request decided). |
| `actions` | `actions.yaml` | `ACT` | Short follow-up items (typically from meetings) with owner, due date and source. |
| `changes` | `changes.yaml` | `CR` | Scope, schedule or resource change requests with requester, impact, approval details and related tasks. |
| `meetings` | `meetings.yaml` | `MTG` | Recorded meetings with date, attendees, linked decisions, actions and minutes document path. |
| `teams` | `teams.yaml` | `TM` | Work streams (not groups of people) with display order, heading, owners and expected output. |
| `capacity` | `capacity.yaml` | — | Working days and leave days per `period` and `person` (keyed by `<period>/<person>`). |
| `objectives` | `objectives.yaml` | `O` | High-level project objectives with kind, measure, target and due date. |
| `budget` | `budget.yaml` | `B` | Cost lines: estimates (`low`, `medium`, `high`), optional `approved`, `actual` and `committed` amounts, `category`, `period`, `vendor` (a `VND-` id), `status` (`planned`, `approved`, `cancelled`), and a per-line `currency` with an optional fixed `rate`. |
| `roster` | `roster.yaml` | — | Project people: `slug` (key used by `owner` and `editor` fields), full `name`, `role` and optional `areas`. |

## Optional registers

Templates live in `assets/starter/optional-registers/` and are created on first use.

| Register | File | Prefix | Holds |
| --- | --- | --- | --- |
| `requirements` | `requirements.yaml` | `REQ` | Functional, quality or constraint conditions the product must meet (`description` holds the statement), with acceptance criteria, `related_tasks`, and optional `applies_to` (affected role or component) and `related` (other `REQ-` ids). The view hides `applies_to` and `related` until a requirement uses them. |
| `tests` | `tests.yaml` | `TST` | Test cases and verification steps linked to `requirement`, `task` or `related_tasks` (one id or a list), or `issue`, with optional `scenario` and `priority`, status and evidence. The view hides `scenario`, `priority` and `related_tasks` until a test uses them, adds `## By priority` when a test has a priority and `## Regression pack` when a test has `regression: true`. |
| `environments` | `environments.yaml` | `ENV` | Runtime environments (`local`, `test`, `staging`, `production`) with location, branch, deploy note and variable names (never secret values). |
| `permissions` | `permissions.yaml` | `PERM` | Access rules mapping `resource` and `action` to `roles` (map of role name in `domain.roles` to condition text, or `""` for unconditional). |
| `facts` | `facts.yaml` | `FACT` | Key/value rows (`item`, `value`) that fit no other register, such as test-data prerequisites (never secret values). |
| `lessons` | `lessons.yaml` | `LL` | Whole-project lessons learned with `phase`, `category`, summary, `root_cause` and `recommendation`. |
| `benefits` | `benefits.yaml` | `BEN` | Promised project benefits and expected dis-benefits with optional `effect` (`benefit` when empty, or `disbenefit`), `kind` (category), `metric`, `baseline`, `target`, `actual` and `review_date`. |
| `stakeholders` | `stakeholders.yaml` | `STK` | People or groups outside the delivery team with influence, interest, expectations, channel and cadence (roles or channel names only; no personal contact details). |
| `vendors` | `vendors.yaml` | `VND` | Vendor contracts with `vendor`, `item`, `contract_ref`, `start`, `end`, `renewal`, numeric `value` and `currency` (contract references only; no contract copies or credentials). Open vendors with a renewal or end date past or near appear in the overdue report. |
| `questions` | `questions.yaml` | `Q` | Questions for the client with `topic`, `status` (`open`, `sent`, `answered`, `dropped`), `sent_on`, `answered_on`, a short `answer` and the ids it changed in `updates`. |
| `raci` | `raci.yaml` | `RACI` | Deliverable accountability rows naming `responsible`, single `accountable`, `consulted` and `informed` (roster slugs or role names). |

## Related

- How-to: [Track tasks, risks and other register entries](../how-to/track-tasks-and-risks.md), [Take tasks and decisions from chat exports](../how-to/take-tasks-from-chat-exports.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Tutorial: [Walkthrough: the Acme project](../tutorials/walkthrough.md)
- Sibling reference: [Configuration reference](configuration.md), [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml), [`conventions.md`](../../skills/pmo-docs/references/conventions.md), [`GLOSSARY.md`](../../GLOSSARY.md)
