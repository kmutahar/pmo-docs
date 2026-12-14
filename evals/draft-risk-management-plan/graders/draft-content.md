---
type: llm
focus:
  source: file
  path: pmo/documents/Risk management plan.md
---

The draft risk management plan satisfies all of the following:
1. Front matter has `type: risk-management-plan`, `status: draft`, `last_updated` set to `2026-03-15`, `editor: sam`; and either no `source_hashes` (the script that writes it cannot run here) or real hex hashes, never a placeholder or made-up value.
2. Quotes the effective config values for `vocab.risk_level` (`low`, `medium`, `high`) and `vocab.risk_status` (`open`, `mitigating`, `closed`, `occurred`), and uses only Acme roster names (`Sam Example`, `Alice Example`, `Bob Example`) in Roles and responsibilities.
3. References the risks register/view or the project plan Risks table under Records used instead of repeating the full risk register table inside this plan.
4. Invents no numeric escalation thresholds, day limits, or review frequencies absent from Acme config/registers (marks unstated items as not recorded or not set, leaves Approval blank, and lists gaps under Open questions).
