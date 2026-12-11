---
type: llm
focus:
  source: file
  path: pmo/documents/Cost management plan.md
---

The draft cost management plan satisfies all of the following:
1. Front matter has `type: cost-management-plan`, `status: draft`, `last_updated` set to `2026-03-15`, `editor: sam`, and `source_hashes` covering `budget`, `vocab.budget_category`, `project.currency`, `project.exchange_rates`, and `project.rag_amber_budget_over_percent`.
2. Quotes the effective Acme config values: categories `capex`, `opex`, `vendor`, `internal`; project currency `USD`; exchange rate `EUR: 1.08`; and amber over-budget limit `10` (10%).
3. References the budget register/view or `budget-report` under Records used instead of repeating the full budget report tables inside this plan.
4. Invents no extra spending caps, variance thresholds, or reporting frequencies absent from Acme config/registers (marks unstated items as not recorded or not set, leaves Approval blank, and lists gaps under Open questions).
