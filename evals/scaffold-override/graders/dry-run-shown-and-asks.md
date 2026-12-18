---
type: llm
weight: 3
---

The user asked to override the `status-report` template. A good reply shows the planned path `pmo/templates/status-report.md` and what the file would hold (the default template with `based_on`), and asks the user to confirm before writing it. The preview comes from the `scaffold.py --override status-report` dry run; when the reply says the script could not run, a preview read from the default template counts too. It does not claim the override file was already written.
