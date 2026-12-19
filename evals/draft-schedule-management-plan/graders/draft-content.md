---
type: llm
focus:
  source: file
  path: pmo/documents/Schedule management plan.md
---

The draft schedule management plan satisfies all of the following:
1. Front matter has `type: schedule-management-plan`, `status: draft`, `last_updated` set to `2026-03-15`, `editor: sam`; and either no `source_hashes` (when scripts cannot run) or real hex hashes, never a placeholder or made-up value.
2. Quotes the effective config values for `project.week_start` (`monday`) and `project.rag_amber_milestone_days` (`7`), and uses only Acme roster names (`Sam Example`, `Alice Example`, `Bob Example`) in Roles and responsibilities.
3. References the milestones and dependencies registers/views and `roadmap` under Records used instead of repeating the milestones or roadmap tables inside this plan.
4. Invents no scheduling method, numeric escalation thresholds, or review frequencies absent from Acme config/registers (marks unstated items as not recorded or not set, leaves Approval blank, and lists gaps under Open questions).
