"""Tests for the status document generators on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_gen_status"""
import unittest

from tests.helpers import AcmeCase, fill_prose_none, fill_prose_progress, set_draft_lang, tool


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


class TestSprintReview(AcmeCase):
    def test_en_deterministic_and_register_numbers(self):
        code1, out1, err1 = tool("generate.py", self.root, "sprint-review", "2026-03", "--as-of", "2026-03-15", "--stdout")
        code2, out2, _ = tool("generate.py", self.root, "sprint-review", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code1, 0, err1)
        self.assertEqual(code2, 0)
        self.assertEqual(out1, out2)

        self.assertIn("type: sprint-review", out1)
        self.assertIn("**Period:** 2026-03", out1)
        self.assertIn("**Planned:** 4 tasks - **Delivered:** 1 (25%) - **Dropped:** 0 - **Carried over:** 3", out1)
        # Goal progress
        self.assertIn("| `GL-001` | Launch portal beta | Beta site | 0/2 | not accepted | in-progress |", out1)
        self.assertIn("| `GL-002` | Publish user guide | Guide | 1/1 | 2026-03-01 | done |", out1)
        # Completed tasks
        self.assertIn("| `T-003` | Write API outline | `GL-002` | Alice Example | done |", out1)
        # Carried over
        self.assertIn("| `T-001` | Set up staging server | `GL-001` | Alice Example | 2026-03-10 | in-progress |", out1)
        self.assertIn("| `T-002` | Design login page | `GL-001` | Bob Example | 2026-03-25 | not-started |", out1)
        self.assertIn("| `T-004` | Pick a payment vendor | none | Bob Example | 2026-04-01 | blocked |", out1)
        # Open issues and changes (I-004 resolved and CR-002 approved excluded)
        self.assertIn("| `I-001` | Typo on home page | Bob Example | open |", out1)
        self.assertIn("| `I-002` | Slow search | Alice Example | in-progress |", out1)
        self.assertIn("| `I-003` | Login fails on staging | Alice Example | open |", out1)
        self.assertIn("| `CR-001` | Add dark mode | not set | proposed |", out1)
        self.assertNotIn("`I-004`", out1)
        self.assertNotIn("`CR-002`", out1)

    def test_dropped_task_not_counted_in_goal_progress(self):
        tasks = self.root / "pmo/registers/tasks.yaml"
        tasks.write_text(
            tasks.read_text(encoding="utf-8") + '  - {id: T-005, title: "Old banner", goal: GL-001, owner: bob, status: dropped, period: "2026-03", origin: stated}\n',
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "sprint-review", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Dropped:** 1", out)
        self.assertIn("| `GL-001` | Launch portal beta | Beta site | 0/2 |", out)

    def test_weekly_period_supported(self):
        code, out, err = tool("generate.py", self.root, "sprint-review", "--week", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Period:** 2026-W11", out)
        self.assertIn("**Planned:** 4 tasks - **Delivered:** 1 (25%) - **Dropped:** 0 - **Carried over:** 3", out)

    def test_en_structure_check_and_check_flag(self):
        code, _, err = tool("generate.py", self.root, "sprint-review", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Sprint review.md"
        self.assertTrue(doc.exists())
        doc.write_text(fill_prose_none(doc.read_text(encoding="utf-8")), encoding="utf-8")

        code, out, err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, out + err)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "sprint-review", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Sprint review.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("dir: rtl", text)
        self.assertIn("## الملخص", text)
        self.assertIn("## تقدّم الأهداف", text)
        self.assertIn("## المهام المكتملة", text)
        self.assertIn("## المهام المرحّلة", text)
        self.assertIn("## المشكلات والتغييرات المفتوحة", text)
        self.assertIn("`GL-001`", text)
        self.assertIn("`T-003`", text)

        doc.write_text(fill_prose_none(text), encoding="utf-8")
        code, out, err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, out + err)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)


class TestStakeholderUpdate(AcmeCase):
    def test_en_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "stakeholder-update", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Stakeholder update.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("- Write API outline", text)
        self.assertIn("- Staging ready", text)
        self.assertIn("- Host on shared cloud", text)
        self.assertIn("- Add dark mode", text)
        self.assertIn("- Pick a payment vendor", text)
        self.assertIn("- Vendor delay", text)
        self.assertIn("- Login fails on staging", text)
        # Low-severity open issue and resolved critical issue excluded
        self.assertNotIn("Typo on home page", text)
        self.assertNotIn("Staging down", text)

        doc.write_text(fill_prose_progress(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_dropped_milestone_is_not_reported_as_delivered(self):
        ms = self.root / "pmo/registers/milestones.yaml"
        t = ms.read_text(encoding="utf-8")
        line = next(x for x in t.splitlines() if "id: M-001" in x)
        ms.write_text(t.replace(line, line.replace("status: in-progress", "status: dropped")), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "stakeholder-update", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotIn("Staging ready", out)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "stakeholder-update", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Stakeholder update.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("- Vendor delay", text)

        doc.write_text(fill_prose_progress(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
