"""Tests for the change-request generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_change_request"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestChangeRequest(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "change-request", "--entry", "CR-001", "--as-of", "2026-03-06")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-06 - Change request CR-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Change request CR-001 - Add dark mode", text)
        self.assertIn("| Requested by | Bob Example |", text)
        self.assertIn("| Related tasks | `T-002` |", text)
        self.assertIn("Users asked for a dark theme", text)
        self.assertIn("| not set | not set | proposed |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "change-request", "--entry", "CR-001", "--as-of", "2026-03-06")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("| مقدّم الطلب | Bob Example |", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
