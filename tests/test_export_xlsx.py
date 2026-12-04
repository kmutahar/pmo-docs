"""Tests for scripts/export.py --xlsx on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_export_xlsx"""
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "skills/pmo-docs/scripts/export.py"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
sys.dont_write_bytecode = True


def run(project, *args):
    p = subprocess.run([sys.executable, str(TOOL), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


class ExportXlsx(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)
        self.folder = self.root / "pmo/exports"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def workbook(self):
        return zipfile.ZipFile(self.folder / "workbook.xlsx")

    def test_package_parts_are_all_valid_xml(self):
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        with self.workbook() as z:
            parts = z.namelist()
            self.assertIn("[Content_Types].xml", parts)
            self.assertIn("_rels/.rels", parts)
            self.assertIn("xl/workbook.xml", parts)
            self.assertIn("xl/worksheets/sheet1.xml", parts)
            for part in parts:
                ET.fromstring(z.read(part))  # any malformed part would raise

    def test_tab_names_and_formulas(self):
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        with self.workbook() as z:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            names = [s.get("name") for s in wb.iter(NS + "sheet")]
            for expected in ("Summary", "Tasks", "Milestones", "RAID", "Budget", "Stakeholders"):
                self.assertIn(expected, names)
            summary = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
            formulas = [f.text for f in summary.iter(NS + "f")]
            self.assertTrue(any(f and f.startswith("COUNTIF") for f in formulas), formulas)
            self.assertTrue(any(f and f.startswith("SUM") for f in formulas), formulas)
            tasks = ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
            texts = [t.text or "" for t in tasks.iter(NS + "t")]
            self.assertTrue(any("Set up staging server" in t for t in texts))

    def test_inline_string_cells_declare_type(self):
        # A third-party reader silently shows empty cells when the required
        # t="inlineStr" attribute is missing, even though <is><t> is present.
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        checked = 0
        with self.workbook() as z:
            for part in z.namelist():
                if not part.startswith("xl/worksheets/sheet"):
                    continue
                ws = ET.fromstring(z.read(part))
                for c in ws.iter(NS + "c"):
                    if c.find(NS + "is") is not None:
                        self.assertEqual(c.get("t"), "inlineStr", c.attrib)
                        checked += 1
                    elif c.find(NS + "f") is not None:
                        self.assertEqual(c.get("t"), "n", c.attrib)
        self.assertGreater(checked, 0)

    def test_frozen_header_and_autofilter(self):
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        with self.workbook() as z:
            ws = ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
            panes = [e.get("state") for e in ws.iter(NS + "pane")]
            self.assertIn("frozen", panes)
            filters = [e.get("ref") for e in ws.iter(NS + "autoFilter")]
            self.assertTrue(filters and filters[0].startswith("A1:"), filters)

    def test_manifest_protects_hand_made_file_and_keeps_csv(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / "notes.csv").write_text("hand made", encoding="utf-8")
        code, out = run(self.root, "--csv")
        self.assertEqual(code, 0, out)
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.folder / "notes.csv").read_text(encoding="utf-8"), "hand made")
        manifest = (self.folder / ".generated").read_text(encoding="utf-8")
        self.assertIn("workbook.xlsx", manifest)
        self.assertIn("tasks.csv", manifest)
        # a hand-made workbook is never overwritten
        (self.folder / "workbook.xlsx").write_bytes(b"not a zip")
        (self.folder / ".generated").write_text("tasks.csv\n", encoding="utf-8")
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        self.assertNotEqual((self.folder / "workbook.xlsx").read_bytes(), b"not a zip")

    def test_out_flag_and_inside_check(self):
        code, out = run(self.root, "--xlsx", "--out", "pmo/other")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "pmo/other/workbook.xlsx").exists())
        code, out = run(self.root, "--xlsx", "--out", "../outside")
        self.assertEqual(code, 2, out)
        self.assertIn("must stay inside the project", out)

    def test_mode_requirements(self):
        code, out = run(self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("exactly one mode", out)
        code, out = run(self.root, "--csv", "--xlsx")
        self.assertEqual(code, 2, out)
        code, out = run(self.root, "--xlsx", "--register", "tasks")
        self.assertEqual(code, 2, out)
        code, out = run(self.root, "--help")
        self.assertEqual(code, 0, out)
        self.assertIn("--xlsx", out)
        self.assertFalse(self.folder.exists())

    def test_optional_tabs_absent_when_register_missing(self):
        (self.root / "pmo/registers/requirements.yaml").unlink()
        code, out = run(self.root, "--xlsx")
        self.assertEqual(code, 0, out)
        with self.workbook() as z:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            names = [s.get("name") for s in wb.iter(NS + "sheet")]
            self.assertNotIn("Requirements", names)


if __name__ == "__main__":
    unittest.main()
