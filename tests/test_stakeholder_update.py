"""Tests for the stakeholder-update generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_stakeholder_update"""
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
    return re.sub(r"\{\{[^{}\n]+\}\}", "Progress continues on schedule.", text)


class TestStakeholderUpdate(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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

        doc.write_text(fill_prose(text), encoding="utf-8")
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

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


if __name__ == "__main__":
    unittest.main()
