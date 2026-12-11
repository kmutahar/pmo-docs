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
   Follow `references/draft.md` from step 2.

5. **Reply**
   Add to the usual reply: the registers read, and which of their entries are still `origin: proposed`.

## Where the content comes from

| Document | Content comes from | Ask only if missing |
|---|---|---|
| discovery-notes | the user's brief; no registers | the problem or opportunity |
| project-proposal | the discovery notes or the user's brief; no registers | purpose, recommendation |
| feasibility-study | `objectives`, `assumptions`, `risks`, the proposal or notes; at least two approaches (one may be do nothing); a rating nobody gave is `not assessed` | the question, the approaches |
| business-case | `objectives`, `budget`, `risks`, `benefits` when it exists (`effect: disbenefit` entries go under costs or risks), the feasibility study; always keep Do nothing; a figure nobody gave is `not set`; Gate 0 stays blank | the options, costs, benefits and their measures |
| project-charter | `objectives`, `goals`, `budget`, `assumptions`, `roster`, `stakeholders` when present | purpose, in and out of scope, who approves |
| stakeholder-plan | generated (`generate.py` pre-fills summary and communication matrix); `stakeholders`, `roster` | message or document per audience, engagement approach, escalation path |
| project-plan | generated (`generate.py` pre-fills tables from registers); `tasks`, `milestones`, `goals`, `teams`, `risks`, `assumptions`, `dependencies`, `changes`, `roster` | the objective of the period |
| roadmap | `milestones`, `goals`, `dependencies`; Now is the current period | what is Next and Later, target months |
| weekly-plan | `tasks` (in progress, due this week, carried over), `actions`, `capacity`; use `--week` with `where.py` | leave this week, any priority change |
| capacity-plan | `capacity`, open tasks per owner, `roster` | working days and leave per person |
| quality-plan | `requirements`, `tests` (one row per `vocab.test_kind` in use), `environments`, `goals` (`acceptance`, `accepted_by`); definition of done from `SKILL.md`, plus the house rules (`paths.house_rules`); a requirement with no linked test is flagged, not invented | quality standards, review gates |
| budget-report | generated (`generate.py` pre-fills summary, budget lines, variance tables and over-budget list from `budget`; amounts need `project.currency`); `changes` (accepted change requests whose impact touches cost, listed by id) | nothing |
| team-checklist | generated (`generate.py` pre-fills checklist from registers); `tasks`, `teams`, `milestones` | nothing |


## Do not

- Break a rule in `SKILL.md`: Working rules "Never sign for a person", "Empty values".
- Edit registers while drafting, unless the user gave new facts (then `references/track.md` first).
