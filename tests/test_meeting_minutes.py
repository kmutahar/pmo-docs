"""Tests for the meeting-minutes generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_meeting_minutes"""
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


class TestMeetingMinutes(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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
