"""Tests for the benefits-management-plan generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_benefits_management_plan"""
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


class TestBenefitsManagementPlan(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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


if __name__ == "__main__":
    unittest.main()
