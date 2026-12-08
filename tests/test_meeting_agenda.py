"""Tests for the meeting-agenda doc type. Run from the repo root: python3 -m unittest tests.test_meeting_agenda"""
import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills/pmo-docs/scripts"))
import pmo_common as pc  # noqa: E402
import structure_check  # noqa: E402

TEMPLATE = ROOT / "skills/pmo-docs/assets/templates/meeting-agenda.md"


class MeetingAgenda(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(ROOT / "examples/acme", self.root)
        self.addCleanup(shutil.rmtree, self.root.parent)

    def test_config_block_is_internal_and_dated(self):
        info = pc.load_config(self.root)["doc_types"]["meeting-agenda"]
        self.assertEqual(info["name"], "{date} - {title}.md")
        self.assertIs(info["publish"], False)
        self.assertIn("risks", info["generated_from"])

    def test_every_table_has_a_minutes_column(self):
        headers = [ln for ln in TEMPLATE.read_text(encoding="utf-8").splitlines() if ln.startswith("| ID ")]
        self.assertEqual(len(headers), 4)
        for line in headers:
            self.assertTrue(line.endswith("| Minutes |"), line)

    def test_a_filled_agenda_passes_the_structure_check(self):
        text = re.sub(r"\{\{[^}]*\}\}", "x", TEMPLATE.read_text(encoding="utf-8"))
        doc = self.root / "pmo/documents/2026-03-16 - Meeting agenda.md"
        doc.write_text(text, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = structure_check.main(["--project", str(self.root), str(doc)])
        self.assertEqual(code, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
