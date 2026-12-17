"""Tests for the statement-of-work generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_statement_of_work"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestStatementOfWork(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "statement-of-work", "--entry", "VND-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Statement of work VND-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Statement of work - Example Payments Ltd", text)
        self.assertIn("CT-2026-01", text)
        self.assertIn("not a legal contract", text)
        self.assertIn("| `VND-001` Payment gateway | 2026-01-01 | 2026-12-31 | Renewal: 2026-11-01 |", text)
        self.assertIn("- Contract value: 1200 USD", text)
        # Unlinked budget lines are not attached
        self.assertNotIn("`B-001`", text)
        self.assertIn("no budget lines have vendor `VND-001`", err)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "statement-of-work", "--entry", "VND-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("ليس عقداً قانونياً", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
