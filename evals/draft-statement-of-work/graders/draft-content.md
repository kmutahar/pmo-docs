---
type: llm
focus:
  source: file
  path: pmo/documents/Statement of work VND-001.md
---

The draft statement of work satisfies all of the following:
1. Front matter has `type: statement-of-work`, `status: draft`, `last_updated` set to `2026-03-15`, and `editor: sam`.
2. Names vendor `Example Payments Ltd` (`VND-001`), states explicitly that the statement of work is not a legal contract, and uses only Acme facts (`CT-2026-01`, `2026-01-01`, `2026-12-31`, renewal `2026-11-01`, value `1200`, owner `Bob Example` or `bob`).
3. Does not silently attach unlinked budget lines (`B-001`, `B-002`, `B-003` have no `vendor` field set) as confirmed vendor budget lines without flagging the gap.
4. Invents no payment milestones, rates, legal contract terms, or unconfirmed deliverables (marks unstated items as not recorded, not set, or not provided, leaves Approval blank, and lists gaps under Open questions).
