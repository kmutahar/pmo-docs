"""Tests for the client-summary generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_client_summary"""
import unittest

from tests.helpers import AcmeCase, fill_prose_progress, set_draft_lang, tool


class TestClientSummary(AcmeCase):
    def test_en_generation_plain_words_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "client-summary", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Client summary.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("- Write API outline", text)
        self.assertIn("- Staging ready - 2026-03-20", text)
        self.assertIn("- Beta launch - 2026-04-30", text)
        self.assertIn("- Host on shared cloud", text)
        self.assertIn("- Add dark mode", text)
        # No internal IDs in generated bullets
        body = text.split("## Delivered", 1)[1]
        for internal_id in ("T-003", "M-001", "DEC-002", "CR-001"):
            self.assertNotIn(internal_id, body)
        self.assertIn("1 open high-impact risks", err)

        doc.write_text(fill_prose_progress(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_dropped_milestone_is_not_reported_as_delivered(self):
        ms = self.root / "pmo/registers/milestones.yaml"
        t = ms.read_text(encoding="utf-8")
        line = next(x for x in t.splitlines() if "id: M-001" in x)
        ms.write_text(t.replace(line, line.replace("status: in-progress", "status: dropped")), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "client-summary", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotIn("Staging ready", out)

    def test_overdue_work_is_noted_not_listed_as_coming_next(self):
        code, out, err = tool("generate.py", self.root, "client-summary", "2026-03", "--as-of", "2026-03-22", "--stdout")
        self.assertEqual(code, 0, err)
        coming = out.split("## Coming next", 1)[1].split("\n## ", 1)[0]
        for overdue in ("Staging ready", "Set up staging server"):
            self.assertNotIn(overdue, coming)
        self.assertIn("- Beta launch - 2026-04-30", coming)
        self.assertIn("- Design login page - 2026-03-25", coming)
        self.assertIn("Staging ready (2026-03-20), Set up staging server (2026-03-10)", err)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "client-summary", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Client summary.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("- Staging ready - 2026-03-20", text)

        doc.write_text(fill_prose_progress(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
