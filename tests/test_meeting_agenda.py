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
        shutil.copytree(ROOT / "tests/fixtures/acme", self.root)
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

    def test_generate_en_and_ar_on_acme(self):
        import generate as gen
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--project", str(self.root), "meeting-agenda", "--as-of", "2026-03-16"])
        self.assertEqual(code, 0, err.getvalue())
        doc = self.root / "pmo/documents/2026-03-16 - Meeting agenda.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("| `DEC-002` | Host on shared cloud | Sam Example | not set |", text)
        self.assertIn("| `CR-001` | Add dark mode | Bob Example | not set |", text)
        self.assertNotIn("`DEC-001`", text)
        self.assertNotIn("`CR-002`", text)
        self.assertIn("| `ACT-001` | Send vendor shortlist | Bob Example | 2026-03-12 | not set |", text)
        self.assertNotIn("`ACT-002`", text)
        self.assertIn("| `T-001` | Set up staging server | Alice Example | 2026-03-10 | not set |", text)
        self.assertIn("| `R-001` | Vendor delay | Bob Example | Ask two vendors | not set |", text)
        self.assertNotIn("`R-002`", text)
        doc.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "Weekly sync", text), encoding="utf-8")
        sc_out = io.StringIO()
        with contextlib.redirect_stdout(sc_out):
            self.assertEqual(structure_check.main(["--project", str(self.root), str(doc)]), 0, sc_out.getvalue())
        chk_out = io.StringIO()
        with contextlib.redirect_stdout(chk_out):
            self.assertEqual(gen.main(["--project", str(self.root), "--check", str(doc)]), 0, chk_out.getvalue())

        doc.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8")) + "\nlanguages:\n  draft: ar\n", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--project", str(self.root), "meeting-agenda", "--as-of", "2026-03-16"])
        self.assertEqual(code, 0, err.getvalue())
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`DEC-002`", ar_text)
        doc.write_text(re.sub(r"\{\{[^{}\n]+\}\}", "اجتماع أسبوعي", ar_text), encoding="utf-8")
        sc_out = io.StringIO()
        with contextlib.redirect_stdout(sc_out):
            self.assertEqual(structure_check.main(["--project", str(self.root), str(doc)]), 0, sc_out.getvalue())
        chk_out = io.StringIO()
        with contextlib.redirect_stdout(chk_out):
            self.assertEqual(gen.main(["--project", str(self.root), "--check", str(doc)]), 0, chk_out.getvalue())


if __name__ == "__main__":
    unittest.main()
