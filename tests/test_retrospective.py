"""Tests for the retrospective generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_retrospective"""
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


class TestRetrospective(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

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


if __name__ == "__main__":
    unittest.main()
