---
playbook_version: 1
---

Reads: pmo/config.yaml (doc_types), `where.py` output, and the registers named in the doc type's `generated_from`.

# Plan

Where each planning document gets its content and what to ask. Producing the document is `references/draft.md`; this playbook adds the inputs and checks that are specific to planning. Rules for empty values, filling templates and planning (capacity, dates, dependencies, scope changes) are in `SKILL.md`.

## Steps

1. **Pick the document**
   Use the table below. Ask which one if the request is only "a plan".

2. **Check the inputs**
   Read the registers in the table. Note what is missing. Ask the user only for what is in the "Ask only if missing" column; anything else missing is written as `not set` or `not provided`.

3. **Apply the planning rules** in `SKILL.md` while you draft.

4. **Draft**
   Follow `references/draft.md` from step 1.

5. **Reply**
   Add to the usual reply: the registers read, and which of their entries are still `origin: proposed`.

## Where the content comes from

| Document | Content comes from | Ask only if missing |
|---|---|---|
| discovery-notes | the user's brief; no registers | the problem or opportunity |
| project-proposal | the discovery notes or the user's brief; no registers | purpose, recommendation |
| feasibility-study | `objectives`, `assumptions`, `risks`, the proposal or notes; at least two approaches (one may be do nothing); a rating nobody gave is `not assessed` | the question, the approaches |
| business-case | `objectives`, `budget`, `risks`, `benefits` when it exists (`effect: disbenefit` entries go under costs or risks), the feasibility study; always keep Do nothing; a figure nobody gave is `not set`; Gate 0 stays blank | the options, costs, benefits and their measures |
| benefits-management-plan | generated (`generate.py` pre-fills `Strategic alignment`, `Benefits`, `Measurement and review schedule`, `Dependencies and assumptions`, `Dis-benefits` and `Risks to the benefits`); agent fills `Summary`, `Method`, `Data source`, `Ownership after handover and reporting` and open questions; `benefits`, `objectives`, `risks`, `assumptions` | measurement method, data source, ownership after handover |
| project-charter | generated (`generate.py` pre-fills `Objectives and success measures`, `Deliverables`, `Stakeholders and roles`, `Constraints and assumptions` and `Budget`); agent fills `Purpose`, `Scope`, `Responsibility` cells, `Governance` and open questions; `objectives`, `goals`, `budget`, `assumptions`, `roster`, `stakeholders` when present | purpose, in and out of scope, who approves |
| stakeholder-plan | generated (`generate.py` pre-fills summary and communication matrix); `stakeholders`, `roster` | message or document per audience, engagement approach, escalation path |
| project-plan | generated (`generate.py` pre-fills tables from registers); `tasks`, `milestones`, `goals`, `teams`, `risks`, `assumptions`, `dependencies`, `changes`, `roster` | the objective of the period |
| roadmap | generated (`generate.py` pre-fills `Now` from `goals` and `Milestones` from `milestones`); agent fills `Next`, `Later` and open questions; `milestones`, `goals`, `dependencies` | what is Next and Later, target months |
| weekly-plan | generated (`generate.py --week` pre-fills `Plan by person`, `Carried over from last week` and `Actions due`, marking tasks blocked by open `depends_on` or `dependency`); agent fills `Week goal`, `Risks to the week` and open questions; `tasks`, `actions`, `capacity`, `dependencies` | leave this week, any priority change |
| capacity-plan | generated (`generate.py` pre-fills `Capacity by person`: available days, open tasks, summed `estimate_days` and load per owner, plus unassigned); agent writes `Overloaded or at risk` (with the flag rule), recommendations and questions, and puts each `note:` line in Open questions | working days and leave per person, missing `estimate_days` |
| quality-plan | generated (`generate.py` pre-fills `Test levels`, `Environments`, `Deliverable acceptance criteria` and `Requirements and tests`, flagging untested requirements); agent fills `Quality standards`, `Review gates`, test `Purpose` cells and `Definition of done` (`SKILL.md` plus `paths.house_rules`); `requirements`, `tests`, `environments`, `goals` | quality standards, review gates |
| budget-report | generated (`generate.py` pre-fills summary, budget lines, variance tables and over-budget list from `budget`; amounts need `project.currency`); `changes` (accepted change requests whose impact touches cost, listed by id) | nothing |
| team-checklist | generated (`generate.py` pre-fills checklist from registers); `tasks`, `teams`, `milestones` | nothing |
| risk-management-plan | generated (`generate.py` pre-fills `Records used`, `vocab.risk_level` and `vocab.risk_status`); agent fills `Purpose and scope`, `Approach`, `Roles and responsibilities`, `Categories`, `Rating rule`, `Response types`, `Thresholds and escalation`, `Reporting and review`, `Changing this plan` and open questions; `risks`, house rules | categories, response types, escalation thresholds, review rhythm |
| scope-management-plan | `goals`, `requirements`, house rules; link to `scope-wbs` | how scope is defined, acceptance rules, escalation thresholds, review rhythm |
| requirements-management-plan | `requirements`, `tests`, house rules; link to `functional-requirements` and `quality-plan` | collecting, prioritising and tracing rules, escalation thresholds, review rhythm |
| schedule-management-plan | generated (`generate.py` pre-fills `Records used`, `project.week_start` and `project.rag_amber_milestone_days`); agent fills `Purpose and scope`, `Approach`, `Roles and responsibilities`, `Method`, `Scheduling units`, `Rule`, `Thresholds and escalation`, `Reporting and review`, `Changing this plan` and open questions; `milestones`, `dependencies`, house rules | scheduling method, units, escalation thresholds, review rhythm |
| cost-management-plan | generated (`generate.py` pre-fills `Records used`, `vocab.budget_category`, `project.currency`, `project.exchange_rates` and `project.rag_amber_budget_over_percent`); agent fills `Purpose and scope`, `Approach`, `Roles and responsibilities`, `Estimating (low, medium, high)`, `Rule`, `Thresholds and escalation`, `Reporting and review`, `Changing this plan` and open questions; `budget`, house rules | estimating rules, escalation thresholds, review rhythm |
| resource-management-plan | `roster`, `teams`, `capacity`, `raci`, house rules; link to `capacity-plan` and `raci-matrix` | adding and releasing people, leave rules, escalation thresholds, review rhythm |
| communications-management-plan | generated (`generate.py` pre-fills `Records used`, `project.week_start` and `Channels` from `stakeholders`); agent fills `Purpose and scope`, `Approach`, `Roles and responsibilities`, `Meetings`, `Reports`, `Thresholds and escalation`, `Reporting and review`, `Changing this plan` and open questions; `stakeholders`, `roster`, house rules | meetings, report rhythm, channels, escalation thresholds |
| procurement-management-plan | `vendors`, `budget`, house rules; link to the `vendors` view | supplier selection criteria, contract kinds, renewal tracking, escalation thresholds |
| change-management-plan | generated (`generate.py` pre-fills `Records used` and `vocab.change_status`); agent fills `Purpose and scope`, `Approach`, `Roles and responsibilities`, `Who decides`, `Steps`, `Thresholds and escalation`, `Reporting and review`, `Changing this plan` and open questions; `changes`, house rules | who decides, change steps, escalation thresholds, review rhythm |
| configuration-management-plan | `environments`, house rules | what is under version control, naming and versions, which copy is current, escalation thresholds |
| statement-of-work | generated (`generate.py statement-of-work --entry <VND-id>` pre-fills `Purpose` disclaimer, `Schedule` vendor dates, `Payment` linked budget lines and `Roles`; agent fills `Scope in and out`, `Deliverables`, `Standards`, `Changes` and open questions); `vendors` (`contract_ref` only; not a legal contract), `requirements`, `milestones`, `budget` (linked by `budget.vendor`), `goals`; one per vendor: default file name is `Statement of work <VND-id>.md` (pass `--title "Statement of work <VND-id>"` with `where.py` and at Finish) | the vendor, which goals, requirements and milestones belong to it, scope in and out, payment terms, standards |
| product-description | generated (`generate.py product-description --entry <GL-id>` pre-fills `Purpose`, `Parts`, `Quality criteria`, `Check method` and `Responsibilities`; agent fills `Format`, `Tolerance`, `Reviewer` and open questions); one `goals` entry (`owner`, `accepted_by`, `acceptance`), linked `tasks`, `requirements`, `tests`, `roster`; one per goal: default file name is `Product description <GL-id>.md` (pass `--title "Product description <GL-id>"` with `where.py` and at Finish) | the deliverable (goal), format, tolerance, check method, reviewer |
| development-approach | `goals`, `milestones` (`exit_criteria`) | approach (predictive, adaptive or hybrid) and why, delivery rhythm, per-deliverable differences |
| stage-plan | recipe `references/stage-plan.md` (`generate.py` pre-fills stage dates, `goals`, `milestones`, `tasks`, `roster`, `capacity`, `budget`, `tests`; agent fills prose and `risks`) | stage dates (`--from`/`--to`) or end milestone (`--milestone`), stage goal, tolerances |
| go-live-plan | generated (`generate.py` pre-fills `environments`, `milestones`, open and blocking `tasks`, smoke and acceptance `tests`, and owners from `roster`); agent fills freeze window, go/no-go readiness checklist, cutover sequence, rollback criteria and trigger, launch communications and open questions | freeze window, cutover steps, rollback triggers, launch communications |


## Do not

- Break a rule in `SKILL.md`: Working rules "Never sign for a person", "Empty values".
- Edit registers while drafting, unless the user gave new facts (then `references/track.md` first).
