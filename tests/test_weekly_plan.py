"""Tests for the weekly-plan generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_weekly_plan"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


class TestWeeklyPlan(AcmeCase):
    def test_en_week_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "weekly-plan", "--week", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-W11 - Weekly plan.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("**Week:** 2026-03-09 to 2026-03-15", text)
        self.assertIn("### Alice Example - capacity 18 days", text)
        self.assertIn("| `T-001` | Set up staging server | high | 2026-03-10 | Overdue on purpose |", text)
        self.assertIn("| `ACT-001` | Send vendor shortlist | Bob Example | 2026-03-12 |", text)
        self.assertNotIn("`ACT-002`", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_marks_blocked_chain_and_open_dependency(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(
            tasks_file.read_text(encoding="utf-8")
            + '  - {id: T-005, title: Style login form, team: web, group: ui, priority: low, depends_on: [T-002], owner: bob, status: not-started, due: 2026-03-28, period: 2026-03, notes: ""}\n',
            encoding="utf-8",
        )
        # Month window 2026-03 includes T-001, T-002, T-005; make T-004 due in March to test dependency D-002 too
        tasks_file.write_text(
            tasks_file.read_text(encoding="utf-8").replace("due: 2026-04-01", "due: 2026-03-29"),
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "weekly-plan", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("| `T-002` | Design login page | medium | 2026-03-25 | blocked by `T-001` |", out)
        self.assertIn("| `T-005` | Style login form | low | 2026-03-28 | blocked by `T-002` |", out)
        self.assertIn("| `T-004` | Pick a payment vendor | medium | 2026-03-29 | Waiting for budget; blocked by `D-002` |", out)

        # Carried over from last week marks overdue blocked tasks too
        code2, out2, err2 = tool("generate.py", self.root, "weekly-plan", "--week", "--as-of", "2026-04-02", "--stdout")
        self.assertEqual(code2, 0, err2)
        self.assertIn("- Design login page `T-002` - 2026-03-25 (blocked by `T-001`)", out2)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "weekly-plan", "--week", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-W11 - Weekly plan.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("dir: rtl", text)
        self.assertIn("`T-001`", text)
        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
