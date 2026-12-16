"""Tests for the quality-plan document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_quality_plan"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/quality-plan.md"


class QualityPlan(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Quality plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_requirement_row_without_tests_is_reported(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        head = "| Requirement | Title | Tests |\n|---|---|---|\n"
        bad = text.replace(head + "| x | x | x |", head + "| REQ-1 | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Tests", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "quality-plan", "--title", "Quality plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Quality plan.md", out)

    def test_generate_en_and_ar_on_acme(self):
        import re
        code, out = run("generate.py", self.root, "quality-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, out)
        path = self.root / "pmo/documents/Quality plan.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("| acceptance | 2 | 1 | {{purpose}} |", text)
        self.assertIn("| `ENV-001` Staging | staging | not recorded | Alice Example |", text)
        self.assertIn("| `GL-001` | Launch portal beta | Ten users sign in | Sam Example |", text)
        self.assertIn("| `REQ-001` | Users can log in | `TST-002` |", text)
        self.assertIn("| `REQ-002` | Pages load fast | none |", text)
        self.assertIn("1 requirements have no linked test: REQ-002", out)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "not recorded", text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)

        path.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8")) + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
        code, out = run("generate.py", self.root, "quality-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, out)
        ar_text = path.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`REQ-001`", ar_text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "غير مسجّل", ar_text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)


if __name__ == "__main__":
    unittest.main()
