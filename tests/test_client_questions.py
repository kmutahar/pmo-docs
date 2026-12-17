"""Tests for the client-questions generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_client_questions"""
import unittest

from tests.helpers import AcmeCase, set_draft_lang, tool


class TestClientQuestions(AcmeCase):
    def test_en_and_ar_generation_open_only_and_no_source_hashes(self):
        code, _, err = tool("generate.py", self.root, "client-questions", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-15 - Client questions.md"
        text = doc.read_text(encoding="utf-8")
        self.assertNotIn("source_hashes:", text)
        self.assertIn("## Speed", text)
        self.assertIn("1. Is a two second load time for the home page enough?", text)
        # Sent (Q-002) and answered (Q-003) excluded; no internal IDs
        self.assertNotIn("shared cloud", text)
        self.assertNotIn("email and password", text)
        self.assertNotIn("Q-001", text)
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "client-questions", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("## Speed", ar_text)
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
