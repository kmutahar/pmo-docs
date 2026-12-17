"""Tests for the retrospective generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_retrospective"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestRetrospective(AcmeCase):
    def test_en_period_and_from_to_and_ar(self):
        code, _, err = tool("generate.py", self.root, "retrospective", "2026-03", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Retrospective.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("- Planned vs delivered: 1 of 4 tasks", text)
        self.assertIn("- Changes during the period: 1 (`CR-001`)", text)
        self.assertIn("- Issues and incidents: 4 (`I-001`, `I-002`, `I-003`, `I-004`)", text)
        self.assertIn("| {{improvement}} |", text)
        self.assertNotIn("Send vendor shortlist", text)
        self.assertNotIn("`ACT-002`", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        # --from/--to window
        code, out, err = tool("generate.py", self.root, "retrospective", "--from", "2026-02-01", "--to", "2026-02-28", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("- Changes during the period: 1 (`CR-002`)", out)

        # Arabic
        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "retrospective", "2026-03", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("- المخطط مقابل المنجز: 1 من 4 مهام", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
