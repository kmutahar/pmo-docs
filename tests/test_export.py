"""Tests for scripts/export.py --csv on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_export"""
import csv
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "skills/pmo-docs/scripts/export.py"
sys.dont_write_bytecode = True


def run(project, *args):
    p = subprocess.run([sys.executable, str(TOOL), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


class ExportCsv(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)
        self.folder = self.root / "pmo/exports"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def test_all_registers_with_bom_and_fields(self):
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        files = sorted(p.name for p in self.folder.glob("*.csv"))
        self.assertIn("tasks.csv", files)
        self.assertIn("risks.csv", files)
        raw = (self.folder / "tasks.csv").read_bytes()
        self.assertEqual(raw[:3], b"\xef\xbb\xbf", "UTF-8 BOM")
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        self.assertEqual(rows[0][0], "id")
        self.assertEqual(rows[0][1], "title")
        ids = [r[0] for r in rows[1:]]
        self.assertIn("T-001", ids)
        t3 = next(r for r in rows[1:] if r[0] == "T-003")
        self.assertEqual(t3[14], "TST-001", "list field joined as one cell")

    def test_one_register_flag(self):
        code, out = run(self.root, "--csv", "--register", "tasks")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.folder / "tasks.csv").exists())
        self.assertFalse((self.folder / "risks.csv").exists())
        self.assertIn("tasks.csv", (self.folder / ".generated").read_text(encoding="utf-8"))

    def test_out_flag_and_inside_check(self):
        code, out = run(self.root, "--csv", "--out", "pmo/other")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "pmo/other/tasks.csv").exists())
        code, out = run(self.root, "--csv", "--out", "../outside")
        self.assertEqual(code, 2, out)
        self.assertIn("must stay inside the project", out)

    def test_manifest_protects_hand_made_files(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "notes.csv").write_text("hand made", encoding="utf-8")
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.folder / "notes.csv").read_text(encoding="utf-8"), "hand made")
        self.assertNotIn("notes.csv", (self.folder / ".generated").read_text(encoding="utf-8"))
        # a generated file is replaced on the next run
        (self.folder / "tasks.csv").write_text("tampered", encoding="utf-8")
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        self.assertNotEqual((self.folder / "tasks.csv").read_text(encoding="utf-8-sig"), "tampered")

    def test_generated_file_removed_when_register_gone(self):
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.folder / "risks.csv").exists())
        (self.root / "pmo/registers/risks.yaml").unlink()
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        self.assertFalse((self.folder / "risks.csv").exists())

    def test_help_and_required_mode(self):
        code, out = run(self.root, "--help")
        self.assertEqual(code, 0, out)
        self.assertIn("--csv", out)
        code, out = run(self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("--csv is required", out)
        self.assertFalse(self.folder.exists())

    def test_nothing_written_outside_temp(self):
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        for p in self.root.rglob("*"):
            self.assertTrue(str(p).startswith(str(self.root)), p)


if __name__ == "__main__":
    unittest.main()
