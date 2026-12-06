"""Tests for the project-closure document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_project_closure"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
TEMPLATE = REPO / "skills/pmo-docs/assets/templates/project-closure.md"
HEADINGS = ["Summary", "Objectives and goals", "Schedule", "Budget", "Changes", "Dropped or deferred",
            "Residual risks and issues", "Contract and vendor close-out", "Team and environments", "Sign-off", "Open questions"]


def run(script, root, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / script), "--project", str(root), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


def filled(text):
    """The template with every placeholder replaced by a value, as a finished draft would have it."""
    text = text.replace("{{project}}", "Acme").replace("{{manager}}", "Sam").replace("{{date}}", "2026-03-31")
    out = []
    for line in text.splitlines():
        if line.startswith("|") and "{{" in line:
            line = re.sub(r"\{\{[^}]*\}\}", "x", line)
        elif line.strip() == "- {{question}}":
            line = "- None"
        else:
            line = re.sub(r"\{\{[^}]*\}\}", "Done.", line)
        out.append(line)
    return "\n".join(out) + "\n"


class ProjectClosure(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)
        self.addCleanup(shutil.rmtree, self.root.parent, ignore_errors=True)

    def doc(self, text):
        path = self.root / "pmo/documents/Project closure.md"
        path.write_text(text, encoding="utf-8")
        return path

    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, HEADINGS)

    def test_where_finds_the_type_and_the_document_path(self):
        code, out = run("where.py", self.root, "project-closure", "--title", "Project closure")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Project closure.md", out)
        self.assertIn("template_exists: yes", out)

    def test_filled_draft_passes_the_structure_check(self):
        path = self.doc(filled(TEMPLATE.read_text(encoding="utf-8")))
        code, out = run("structure_check.py", self.root, str(path))
        self.assertEqual(code, 0, out)

    def test_empty_handed_to_fails_the_declared_check(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        text = text.replace("| x | x | x | x |\n\n## Contract", "| R-001 | x | open |  |\n\n## Contract", 1)
        self.assertIn("| R-001 | x | open |  |", text)
        path = self.doc(text)
        code, out = run("structure_check.py", self.root, str(path))
        self.assertEqual(code, 1, out)
        self.assertIn("Handed to", out)

    def test_close_out_rows_cover_people_environments_and_scheduled_runs(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("| Person, environment or scheduled run | Released, retired, kept, stopped or paused | Date |", text)
        self.assertIn("`schedule`", text.split("## Team and environments", 1)[1].split("## Sign-off", 1)[0])

    def test_is_drafted_by_the_agent_not_a_generator(self):
        cfg = (REPO / "skills/pmo-docs/assets/config.default.yaml").read_text(encoding="utf-8")
        block = cfg.split("  project-closure:\n", 1)[1].split("\n  change-request:", 1)[0]
        self.assertNotIn("generator: true", block)

    def test_playbook_and_router_name_it(self):
        self.assertIn("## Project closure", (REPO / "skills/pmo-docs/references/govern.md").read_text(encoding="utf-8"))
        self.assertIn("project closure", (REPO / "skills/pmo-docs/SKILL.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
