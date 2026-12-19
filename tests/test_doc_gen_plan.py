"""Tests for the plan document generators on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_gen_plan"""
import unittest

from tests.helpers import AcmeCase, REPO, fill_prose, filled, set_draft_lang, tool
from tests.test_project_closure import run

QUALITY_PLAN_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/quality-plan.md"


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


class TestBenefitsManagementPlan(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "benefits-management-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Benefits management plan.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("- `O-001` Launch the portal (Beta users: 10)", text)
        self.assertIn("| `BEN-001` | Less time spent writing weekly reports | time | hours per week | not set | not set | Alice Example |", text)
        self.assertIn("| `BEN-001` | 2026-09-30 | not set | not set |", text)
        self.assertIn("- `A-001` The vendor offers a test account (2026-03-31)", text)
        self.assertIn("- `R-001` Vendor delay (Bob Example) - Ask two vendors", text)
        self.assertIn("benefit BEN-001 has no baseline", err)
        self.assertIn("benefit BEN-001 has no target", err)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "benefits-management-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`BEN-001`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class TestProductDescription(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "product-description", "--entry", "GL-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Product description GL-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Product description - Launch portal beta", text)
        self.assertIn("Deliverable `GL-001` (Launch portal beta): output Beta site; objectives `O-001`.", text)
        self.assertIn("- `T-001` Set up staging server", text)
        self.assertIn("- `T-002` Design login page", text)
        self.assertIn("- `REQ-001` Users can log in", text)
        self.assertIn("- `GL-001` Ten users sign in", text)
        self.assertIn("- `TST-002` Login with valid credentials", text)
        self.assertIn("| Alice Example | not set | Sam Example |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "product-description", "--entry", "GL-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`GL-001`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class TestGoLivePlan(AcmeCase):
    def test_en_deterministic_and_register_numbers(self):
        code1, out1, err1 = tool("generate.py", self.root, "go-live-plan", "--as-of", "2026-03-15", "--stdout")
        code2, out2, _ = tool("generate.py", self.root, "go-live-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code1, 0, err1)
        self.assertEqual(code2, 0)
        self.assertEqual(out1, out2)

        self.assertIn("type: go-live-plan", out1)
        self.assertIn("**Date:** 2026-03-15", out1)
        # Environments
        self.assertIn("| `ENV-001` | Staging | staging | staging.example.test | Automatic on merge | Alice Example | active |", out1)
        self.assertIn("| `ENV-002` | Production | production | portal.example.test | Manual release | Alice Example | planned |", out1)
        # Milestones
        self.assertIn("| `M-001` | Staging ready | 2026-03-20 | Alice Example | in-progress | Staging passes smoke tests |", out1)
        self.assertIn("| `M-002` | Beta launch | 2026-04-30 | Bob Example | not-started | Ten users signed in |", out1)
        # Open and blocking tasks: blocked T-004 first, then high T-001, then medium T-002; done T-003 excluded
        self.assertIn("| `T-004` | Pick a payment vendor | Bob Example | medium | 2026-04-01 | blocked | `D-002` |", out1)
        self.assertIn("| `T-001` | Set up staging server | Alice Example | high | 2026-03-10 | in-progress | none |", out1)
        self.assertIn("| `T-002` | Design login page | Bob Example | medium | 2026-03-25 | not-started | `T-001` |", out1)
        self.assertNotIn("`T-003`", out1)
        self.assertLess(out1.index("`T-004`"), out1.index("`T-001`"))
        # Smoke and acceptance tests
        self.assertIn("| `TST-001` | API outline matches the API | acceptance | The outline lists every public endpoint | Alice Example | passed |", out1)
        self.assertIn("| `TST-002` | Login with valid credentials | acceptance | The home page opens | Bob Example | failed |", out1)
        # Notes on stderr
        self.assertIn("note: 1 blocked open tasks: T-004", err1)
        self.assertIn("note: 1 smoke or acceptance tests are not passed: TST-002", err1)

    def test_en_structure_check_and_check_flag(self):
        code, _, err = tool("generate.py", self.root, "go-live-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Go-live plan.md"
        self.assertTrue(doc.exists())
        doc.write_text(fill_prose(doc.read_text(encoding="utf-8")), encoding="utf-8")

        code, out, err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, out + err)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "go-live-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Go-live plan.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("dir: rtl", text)
        self.assertIn("## البيئات", text)
        self.assertIn("## المهام المفتوحة والمحجوبة", text)
        self.assertIn("## خطوات التحقق الأولي", text)
        self.assertIn("## فترة التجميد", text)
        self.assertIn("`ENV-001`", text)
        self.assertIn("`T-004`", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        code, out, err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, out + err)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

    def test_smoke_tests_ordered_before_acceptance_and_other_kinds_excluded(self):
        tests_file = self.root / "pmo/registers/tests.yaml"
        tests_file.write_text(
            tests_file.read_text(encoding="utf-8")
            + '  - {id: TST-003, title: "Home page returns 200", kind: smoke, requirement: null, task: T-001, issue: null, expected: "HTTP 200", status: passed, run_on: 2026-03-14, owner: alice, evidence: "", notes: "", origin: stated}\n'
            + '  - {id: TST-004, title: "Unit helper check", kind: unit, requirement: null, task: T-001, issue: null, expected: "Returns true", status: passed, run_on: 2026-03-14, owner: bob, evidence: "", notes: "", origin: stated}\n',
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "go-live-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`TST-003`", out)
        self.assertNotIn("`TST-004`", out)
        self.assertLess(out.index("`TST-003`"), out.index("`TST-001`"))


class TestProjectCharter(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "project-charter", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Project charter.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("| `O-001` Launch the portal | `GL-001` | Beta users: 10 | 2026-04-30 |", text)
        self.assertIn("| Beta site | Alice Example | `GL-001` |", text)
        self.assertIn("| Project manager | Sam Example | {{responsibility}} |", text)
        self.assertIn("- The vendor offers a test account `A-001`", text)
        self.assertIn("| Hosting | 100 | 150 | 250 | Per month |", text)
        self.assertIn("Amounts in USD.", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "project-charter", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`O-001`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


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


class QualityPlan(AcmeCase):
    def check(self, text):
        path = self.root / "pmo/documents/Quality plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(QUALITY_PLAN_TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_requirement_row_without_tests_is_reported(self):
        text = filled(QUALITY_PLAN_TEMPLATE.read_text(encoding="utf-8"))
        head = "| Requirement | Title | Tests |\n|---|---|---|\n"
        bad = text.replace(head + "| x | x | x |", head + "| REQ-1 | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Tests", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "quality-plan", "--title", "Quality plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Quality plan.md", out)

    def test_generate_en_and_ar_on_acme(self):
        import re
        code, out = run("generate.py", self.root, "quality-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, out)
        path = self.root / "pmo/documents/Quality plan.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("| acceptance | 2 | 1 | {{purpose}} |", text)
        self.assertIn("| `ENV-001` Staging | staging | not recorded | Alice Example |", text)
        self.assertIn("| `GL-001` | Launch portal beta | Ten users sign in | Sam Example |", text)
        self.assertIn("| `REQ-001` | Users can log in | `TST-002` |", text)
        self.assertIn("| `REQ-002` | Pages load fast | none |", text)
        self.assertIn("1 requirements have no linked test: REQ-002", out)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "not recorded", text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)

        path.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8")) + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
        code, out = run("generate.py", self.root, "quality-plan", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, out)
        ar_text = path.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`REQ-001`", ar_text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "غير مسجّل", ar_text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)


if __name__ == "__main__":
    unittest.main()
