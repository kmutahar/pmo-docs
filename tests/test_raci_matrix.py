"""Tests for the raci-matrix document type, generator and structure check on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_raci_matrix"""
import re
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/raci-matrix.md"
HEADINGS = ["Legend", "Matrix", "Notes", "Open questions"]


class RaciMatrix(unittest.TestCase):
    setUp = ll.LessonsLearned.setUp

    def write_doc(self, text):
        doc = self.root / "pmo/documents/RACI matrix.md"
        doc.write_text(text, encoding="utf-8")
        return doc

    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, HEADINGS)

    def test_where_finds_the_type_and_document_path(self):
        code, out, err = run("where.py", self.root, "raci-matrix")
        self.assertEqual(code, 0, err)
        self.assertIn("document: pmo/documents/RACI matrix.md", out)
        self.assertIn("template_exists: yes", out)
        self.assertIn("generated_from: raci, roster, goals, milestones, stakeholders", out)

    def test_generate_on_acme_pivots_roles_and_passes_structure_check(self):
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote pmo/documents/RACI matrix.md", out)
        self.assertEqual(err.strip(), "")

        doc = self.root / "pmo/documents/RACI matrix.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("type: raci-matrix", text)
        self.assertIn("status: draft", text)
        self.assertRegex(text, r'source_hashes: \{raci: "[0-9a-f]+", roster: "[0-9a-f]+", goals: "[0-9a-f]+", milestones: "[0-9a-f]+", stakeholders: "[0-9a-f]+"\}')
        self.assertIn("**Deliverables:** 2 - **Roles:** 5", text)
        self.assertIn("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |", text)
        self.assertIn("| Authentication API `RACI-001` | A | R | C | I |  |", text)
        self.assertIn("| Login page `RACI-002` | A | C | R |  | I |", text)

        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_combined_ra_cell_and_notes_pass_structure_check(self):
        (self.root / "pmo/registers/raci.yaml").write_text(
            "raci:\n"
            "  - {id: RACI-001, deliverable: Release sign-off, responsible: [sam], accountable: sam, consulted: [alice], informed: [], notes: Sam owns and executes sign-off, origin: stated}\n",
            encoding="utf-8",
        )
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("| Deliverable | Sam Example | Alice Example |", out)
        self.assertIn("| Release sign-off `RACI-001` | R/A | C |", out)
        self.assertIn("- `RACI-001`: Sam owns and executes sign-off", out)

        doc = self.write_doc(out)
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_empty_and_missing_raci_register(self):
        (self.root / "pmo/registers/raci.yaml").write_text("raci: []\n", encoding="utf-8")
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: raci register has no entries", err)
        self.assertIn("**Deliverables:** 0 - **Roles:** 0", out)
        self.assertIn("No RACI entries recorded in `pmo/registers/raci.yaml` yet.", out)

        doc = self.write_doc(out)
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

        (self.root / "pmo/registers/raci.yaml").unlink()
        code, out2, err2 = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err2)
        self.assertIn('raci: "none"', out2)
        self.assertIn("note: raci register has no entries", err2)

    def test_raci_structure_check_rules(self):
        code, base, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)

        cases = [
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A | R/A | C | I |  |"),
                "must have exactly one A (found 2)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` |  | R | C | I |  |"),
                "must have exactly one A (found 0)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A |  | C | I |  |"),
                "must have at least one R (found 0)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A | R | X | I |  |"),
                "invalid RACI cell 'X'",
            ),
            (
                base.replace("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |", "| Task | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |"),
                "should start with ['Deliverable']",
            ),
            (
                base.replace("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |\n|---|---|---|---|---|---|\n| Authentication API `RACI-001` | A | R | C | I |  |\n| Login page `RACI-002` | A | C | R |  | I |", "| Deliverable |\n|---|\n| Authentication API |"),
                "followed by one or more columns",
            ),
        ]
        for bad_text, expected in cases:
            with self.subTest(expected=expected):
                doc = self.write_doc(bad_text)
                code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
                self.assertEqual(code, 1, chk_out + chk_err)
                self.assertIn(expected, chk_out)

    def test_docs_and_playbooks_name_raci_and_kickoff(self):
        govern = (REPO / "skills/pmo-docs/references/govern.md").read_text(encoding="utf-8")
        self.assertIn("## RACI matrix", govern)
        self.assertIn("## Project kickoff", govern)
        skill = (REPO / "skills/pmo-docs/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("RACI matrix", skill)
        self.assertIn("project kickoff", skill)
        self.assertIn("`raci-matrix`", (REPO / "skills/pmo-docs/references/extend.md").read_text(encoding="utf-8"))
        glossary = (REPO / "GLOSSARY.md").read_text(encoding="utf-8")
        self.assertIn("`raci-matrix`", glossary)
        self.assertIn("**Project kickoff**:", glossary)


if __name__ == "__main__":
    unittest.main()
