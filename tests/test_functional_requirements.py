"""Tests for the functional-requirements generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_functional_requirements"""
import unittest

from tests.helpers import AcmeCase, fill_prose_none, set_draft_lang, tool


class TestFunctionalRequirements(AcmeCase):
    def test_en_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "functional-requirements", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Functional requirements.md"
        text = doc.read_text(encoding="utf-8")
        # Summary and Requirements: functional REQ-001 only
        self.assertIn("| `REQ-001` | Users can log in | high | accepted |", text)
        self.assertIn("### REQ-001 - Users can log in", text)
        self.assertIn("- **Linked tasks:** `T-002`", text)
        # Quality and constraints: REQ-002
        self.assertIn("| `REQ-002` | Pages load fast | quality | Median load time under 2 s on staging | proposed |", text)

        doc.write_text(fill_prose_none(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "functional-requirements", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Functional requirements.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("### REQ-001 - Users can log in", text)
        self.assertIn("- **المهام المرتبطة:** `T-002`", text)

        doc.write_text(fill_prose_none(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
