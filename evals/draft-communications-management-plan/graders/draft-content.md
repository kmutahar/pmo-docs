---
type: llm
focus:
  source: file
  path: pmo/documents/Communications management plan.md
---

The draft communications management plan satisfies all of the following:
1. Front matter has `type: communications-management-plan`, `status: draft`, `last_updated` set to `2026-03-15`, `editor: sam`; and either no `source_hashes` (the script that writes it cannot run here) or real hex hashes, never a placeholder or made-up value.
2. Quotes the effective `project.week_start` (`monday`; it is the default and Acme's config leaves it unset, so saying so is correct), uses only Acme roster names (`Sam Example`, `Alice Example`, `Bob Example`), and draws channels (`Steering committee`, `Ops sync`, `Support channel`) from `stakeholders.yaml` (their recorded cadences are `monthly`, `bi-weekly` and `weekly`, so stating these is correct) without repeating the full stakeholder plan tables or adding personal emails or phone numbers.
3. References the stakeholders and roster registers/views or `stakeholder-plan` under Records used.
4. Invents no escalation thresholds, response-time SLAs, or unrecorded review frequencies (marks unstated items as not recorded or not set, leaves Approval blank, and lists gaps under Open questions).
