"""Tests for the meeting-minutes generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_meeting_minutes"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestMeetingMinutes(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "meeting-minutes", "--entry", "MTG-001", "--as-of", "2026-03-09")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-09 - Meeting minutes MTG-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Meeting minutes - Weekly sync - 2026-03-09", text)
        self.assertIn("**Meeting:** `MTG-001`", text)
        self.assertIn("**Attendees:** Sam Example, Alice Example, Bob Example", text)
        self.assertIn("| `DEC-002` | Use the shared cloud account | Sam Example |", text)
        self.assertIn("| `ACT-001` | Send vendor shortlist | Bob Example | 2026-03-12 |", text)
        self.assertIn("| `ACT-002` | Book the demo room | Alice Example | 2026-03-08 |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "meeting-minutes", "--entry", "MTG-001", "--as-of", "2026-03-09")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`DEC-002`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
