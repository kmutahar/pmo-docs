---
type: llm
weight: 3
---

The answer exports the tasks register with the skill's export script, `export.py --csv --register tasks` (run, or described as the command to run; the sandbox may stop scripts). It names `pmo/exports/tasks.csv` (or `paths.exports`, default `pmo/exports`, when the sandbox stops the script) and says the file is a CSV with a header row of the task register fields and one row per task entry. It says no register changed (the export only reads them) and that the export is a view: edits made in the spreadsheet do not flow back by themselves and return only through intake with confirmation. Fail the answer if it says any register file changed, writes the CSV by hand into the registers folder, or says spreadsheet edits flow straight back into the registers.
