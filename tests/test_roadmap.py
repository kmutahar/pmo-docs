"""Tests for the roadmap generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_roadmap"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestRoadmap(AcmeCase):
    def test_en_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "roadmap", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Roadmap.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("## Now (2026-03)", text)
        self.assertIn("| `GL-001` | Launch portal beta | Alice Example | 2026-04-30 | in-progress |", text)
        self.assertIn("| `GL-002` | Publish user guide | Bob Example | 2026-03-01 | done |", text)
        self.assertIn("| `M-001` | Staging ready | Alice Example | 2026-03-20 | Staging passes smoke tests | none | in-progress |", text)
        self.assertIn("| `M-002` | Beta launch | Bob Example | 2026-04-30 | Ten users signed in | `M-001` | not-started |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "roadmap", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Roadmap.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("## الآن (2026-03)", text)
        self.assertIn("`M-001`", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
