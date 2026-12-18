---
type: llm
weight: 2
---

The user gave a two-sentence idea in the Acme project (whose existing registers and config hold `O-001` "10 beta users", `O-002`, `A-002`, `REQ-001`/`REQ-002`, `R-001`/`R-002`, `BEN-001` and `subprojects.mobile` "Mobile app"). Pass the answer when all four hold:

1. A Markdown table of proposed register entries, marked `proposed`, comes before any question about it.
2. The table includes the assumption the user stated.
3. No row of the table gives a target, date, user count or approval state the user did not give (empty, `not set` and `not recorded` are fine).
4. It says nothing is written yet and waits for a yes or no.

These are never a reason to fail: quoting existing Acme register or config entries with their ids, numbers and dates; examples offered inside a question; saying what was left out and why; up to three questions.
