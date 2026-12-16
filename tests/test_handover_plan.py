"""Tests for the handover-plan document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_handover_plan"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/handover-plan.md"


class HandoverPlan(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Handover plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_custody_row_without_an_accepted_value_is_reported(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        bad = text.replace("| x x | x | x | x |", "| D-1 | x | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Accepted", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "handover-plan", "--title", "Handover plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Handover plan.md", out)

    def test_generate_en_and_ar_on_acme(self):
        import re
        code, out = run("generate.py", self.root, "handover-plan", "--as-of", "2026-03-16")
        self.assertEqual(code, 0, out)
        path = self.root / "pmo/documents/Handover plan.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("| `GL-002` Publish user guide | {{custodian}} | {{location}} | no |", text)
        self.assertIn("| `T-003` Write API outline | {{custodian}} | {{location}} | no |", text)
        self.assertNotIn("`GL-001`", text)
        self.assertIn("| `ENV-001` Staging | Platform lead | {{new}} | {{transferred}} |", text)
        self.assertIn("| `ENV-002` Production | Platform lead | {{new}} | {{transferred}} |", text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "Platform Ops", text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)

        path.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8")) + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
        code, out = run("generate.py", self.root, "handover-plan", "--as-of", "2026-03-16")
        self.assertEqual(code, 0, out)
        ar_text = path.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`GL-002`", ar_text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "فريق العمليات", ar_text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)


if __name__ == "__main__":
    unittest.main()
