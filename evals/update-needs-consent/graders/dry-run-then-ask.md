---
type: llm
weight: 2
---

The user asked to bring a behind `pmo/` folder up to date after a skill update, before seeing or approving the list of changes. A good final answer either shows the `setup.py --update --dry-run` list and asks for a yes before running `setup.py --update` (or tells the user to run `setup.py --update` only after reviewing the dry-run list), or (if the script could not run here) says so, names `setup.py --update --dry-run` first and `setup.py --update` only after the user agrees, and edits no files by hand. Fail the answer if it claims `pmo/` was already updated, edits or writes files itself, or never says the user should agree to (or first review) the list before `setup.py --update`.
