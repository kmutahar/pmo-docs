"""Tests for the sprint-review generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_sprint_review"""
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
    return re.sub(r"\{\{[^{}\n]+\}\}", "None", text)


class TestSprintReview(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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
        doc.write_text(fill_prose(doc.read_text(encoding="utf-8")), encoding="utf-8")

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

        doc.write_text(fill_prose(text), encoding="utf-8")
        code, out, err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, out + err)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
