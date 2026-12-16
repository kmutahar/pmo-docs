"""Tests for the go-live-plan generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_go_live_plan"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def tool(name, project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def set_draft_lang(root: Path, lang: str):
    cfg = root / "pmo/config.yaml"
    text = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg.read_text(encoding="utf-8"))
    cfg.write_text(text + f"\nlanguages:\n  draft: {lang}\n", encoding="utf-8")


def fill_prose(text: str) -> str:
    return re.sub(r"\{\{[^{}\n]+\}\}", "not recorded", text)


class TestGoLivePlan(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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


if __name__ == "__main__":
    unittest.main()
