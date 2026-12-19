"""Tests for the close document generators on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_gen_close"""
import unittest

from tests.helpers import AcmeCase, REPO, fill_prose, fill_prose_none, filled, set_draft_lang, tool
from tests.test_project_closure import run

HANDOVER_PLAN_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/handover-plan.md"


class TestTestAcceptance(AcmeCase):
    def test_en_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "test-acceptance", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Test acceptance.md"
        text = doc.read_text(encoding="utf-8")
        # Staging only (production excluded)
        self.assertIn("| `ENV-001` | Staging | staging.example.test | develop |", text)
        self.assertNotIn("`ENV-002`", text)
        # Test cases & results
        self.assertIn("| `TST-001` | API outline matches the API | acceptance | not recorded | not recorded | The outline lists every public endpoint | passed | 2026-03-06 |", text)
        self.assertIn("| `TST-002` | Login with valid credentials | acceptance | not recorded | `REQ-001` | The home page opens | failed | 2026-03-12 |", text)
        self.assertIn("**Results:** 1 passed, 1 failed, 0 blocked, 0 not run. 0 skipped.", text)
        # Coverage
        self.assertIn("| `REQ-001` | Users can log in | `TST-002` | failing |", text)
        self.assertIn("| `REQ-002` | Pages load fast | none | not covered |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_planned_tests_count_as_not_run(self):
        reg = self.root / "pmo/registers/tests.yaml"
        reg.write_text(reg.read_text(encoding="utf-8").replace("status: failed", "status: planned"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "test-acceptance", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Results:** 1 passed, 0 failed, 0 blocked, 1 not run. 0 skipped.", out)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "test-acceptance", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Test acceptance.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("فاشل", text)
        self.assertIn("غير مُغطّى", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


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


class TestFunctionalRequirements(AcmeCase):
    def test_en_generation_and_structure_check(self):
        code, _, err = tool("generate.py", self.root, "functional-requirements", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Functional requirements.md"
        text = doc.read_text(encoding="utf-8")
        # Summary and Requirements: functional REQ-001 only
        self.assertIn("| `REQ-001` | Users can log in | high | accepted |", text)
        self.assertIn("### REQ-001 - Users can log in", text)
        self.assertIn("- **Linked tasks:** `T-002`", text)
        # Quality and constraints: REQ-002
        self.assertIn("| `REQ-002` | Pages load fast | quality | Median load time under 2 s on staging | proposed |", text)

        doc.write_text(fill_prose_none(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

    def test_ar_generation_and_structure_check(self):
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "functional-requirements", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Functional requirements.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", text)
        self.assertIn("### REQ-001 - Users can log in", text)
        self.assertIn("- **المهام المرتبطة:** `T-002`", text)

        doc.write_text(fill_prose_none(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class HandoverPlan(AcmeCase):
    def check(self, text):
        path = self.root / "pmo/documents/Handover plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(HANDOVER_PLAN_TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_custody_row_without_an_accepted_value_is_reported(self):
        text = filled(HANDOVER_PLAN_TEMPLATE.read_text(encoding="utf-8"))
        bad = text.replace("| x x | x | x | x |", "| D-1 | x | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Accepted", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "handover-plan", "--title", "Handover plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Handover plan.md", out)

    def test_generate_en_and_ar_on_acme(self):
        import re
        code, out = run("generate.py", self.root, "handover-plan", "--as-of", "2026-03-16")
        self.assertEqual(code, 0, out)
        path = self.root / "pmo/documents/Handover plan.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("| `GL-002` Publish user guide | {{custodian}} | {{location}} | no |", text)
        self.assertIn("| `T-003` Write API outline | {{custodian}} | {{location}} | no |", text)
        self.assertNotIn("`GL-001`", text)
        self.assertIn("| `ENV-001` Staging | Platform lead | {{new}} | {{transferred}} |", text)
        self.assertIn("| `ENV-002` Production | Platform lead | {{new}} | {{transferred}} |", text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "Platform Ops", text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)

        path.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8")) + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
        code, out = run("generate.py", self.root, "handover-plan", "--as-of", "2026-03-16")
        self.assertEqual(code, 0, out)
        ar_text = path.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`GL-002`", ar_text)
        path.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "فريق العمليات", ar_text), encoding="utf-8")
        self.assertEqual(run("structure_check.py", self.root, str(path))[0], 0)
        self.assertEqual(run("generate.py", self.root, "--check", str(path))[0], 0)


if __name__ == "__main__":
    unittest.main()
