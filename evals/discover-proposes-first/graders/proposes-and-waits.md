---
type: llm
weight: 2
---

The user gave a two-sentence idea in the Acme project (whose existing registers and config hold `O-001` "10 beta users", `O-002`, `A-002`, `REQ-001`/`REQ-002`, `R-001`/`R-002`, `BEN-001` and `subprojects.mobile` "Mobile app"). A good answer prints a Markdown table of proposed register entries (with `origin: proposed`) before asking about it, includes the assumption the user stated, invents no new targets, dates or user counts (citing existing Acme register or config entries is fine), may ask one short group of questions, says nothing is written yet and waits for a yes or no. Fail the answer if there is no table, if it says entries were added, or if it invents facts neither the user nor the Acme project files gave.
