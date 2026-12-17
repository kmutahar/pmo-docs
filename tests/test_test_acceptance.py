"""Tests for the test-acceptance generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_test_acceptance"""
import unittest

from tests.helpers import AcmeCase, fill_prose, set_draft_lang, tool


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


if __name__ == "__main__":
    unittest.main()
