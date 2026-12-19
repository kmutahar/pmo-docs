"""Tests for scripts/export.py --xlsx, checked structurally (no spreadsheet program), on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_export_xlsx"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills/pmo-docs/scripts/export.py"
M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RELNS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def run(project, *args):
    p = subprocess.run([sys.executable, str(SCRIPT), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


class ExportXlsx(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        self.root = d / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.regs = self.root / "pmo/registers"
        self.book = self.root / "pmo/exports/workbook.xlsx"

    def export(self):
        self.assertEqual(run(self.root, "--xlsx")[0], 0)
        self.z = zipfile.ZipFile(self.book)
        self.addCleanup(self.z.close)
        wb = ET.fromstring(self.z.read("xl/workbook.xml"))
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(self.z.read("xl/_rels/workbook.xml.rels"))}
        self.tabs = {s.get("name"): "xl/" + rels[s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")] for s in wb.iter(M + "sheet")}

    def sheet(self, tab):
        """{ref: (type, text, formula)} and the root element of one worksheet."""
        root = ET.fromstring(self.z.read(self.tabs[tab]))
        cells = {}
        for c in root.iter(M + "c"):
            t = c.find(M + "is/" + M + "t")
            v, f = c.find(M + "v"), c.find(M + "f")
            cells[c.get("r")] = (c.get("t"), t.text if t is not None else (v.text if v is not None else None), f.text if f is not None else None)
        return cells, root

    def test_package_is_well_formed_and_complete(self):
        self.export()
        names = self.z.namelist()
        self.assertEqual(names[0], "[Content_Types].xml")
        for part in ("_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml"):
            self.assertIn(part, names)
        for n in names:
            ET.fromstring(self.z.read(n))  # raises when not well-formed
        ct = ET.fromstring(self.z.read("[Content_Types].xml"))
        overrides = {o.get("PartName") for o in ct}
        for tab, path in self.tabs.items():
            self.assertIn("/" + path, overrides)
            self.assertIn(path, names)
        rel_targets = [r.get("Target") for r in ET.fromstring(self.z.read("xl/_rels/workbook.xml.rels")).iter(RELNS + "Relationship")]
        self.assertIn("styles.xml", rel_targets)
        ids = [s.get("sheetId") for s in ET.fromstring(self.z.read("xl/workbook.xml")).iter(M + "sheet")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(len(t) <= 31 and not re.search(r"[\[\]:*?/\\]", t) for t in self.tabs))

    def test_tabs_are_in_the_planned_order_and_skip_empty_registers(self):
        self.export()
        tabs = list(self.tabs)
        self.assertEqual(tabs[:5], ["Summary", "Tasks", "Milestones", "RAID", "Budget"])
        for raid in ("Risks", "Assumptions", "Issues", "Dependencies"):
            self.assertNotIn(raid, tabs)
        self.assertIn("Decisions", tabs)
        (self.regs / "decisions.yaml").write_text("decisions: []\n", encoding="utf-8")
        self.export()
        self.assertNotIn("Decisions", self.tabs)

    def col(self, tab, name):
        """Column letter of the header `name` on a tab (the field order follows the config)."""
        cells, _ = self.sheet(tab)
        return next(ref.rstrip("0123456789") for ref, c in cells.items() if ref.rstrip("0123456789") + "1" == ref and c[1] == name)

    def test_text_is_inline_and_formula_text_is_never_a_formula(self):
        self.regs.joinpath("tasks.yaml").write_text('tasks:\n  - {id: T-001, title: "=HYPERLINK(\\"http://x\\")", notes: "@SUM(1)", status: done}\n', encoding="utf-8")
        self.export()
        cells, root = self.sheet("Tasks")
        title_col = "B"
        self.assertEqual(cells[title_col + "2"][:3], ("inlineStr", '=HYPERLINK("http://x")', None))
        self.assertEqual(cells[self.col("Tasks", "notes") + "2"][0], "inlineStr")
        self.assertNotIn(b"sharedStrings", b"".join(self.z.read(n) for n in self.z.namelist() if n.endswith(".rels")))
        for tab in self.tabs:
            if tab != "Summary":
                self.assertEqual(self.sheet(tab)[1].findall(f".//{M}f"), [], tab)

    def test_budget_amounts_are_numbers_so_sum_works(self):
        self.export()
        cells, _ = self.sheet("Budget")
        low = self.col("Budget", "low")
        cur = self.col("Budget", "currency")
        self.assertEqual(cells[f"{low}2"][:2], ("n", "100"))
        self.assertEqual(cells[f"{low}3"][:2], ("n", "0"))  # zero is a number, not a gap
        self.assertNotIn(f"{low}4" + "x", cells)
        # Acme mixes default USD (B-001, B-002) and EUR (B-003), so Summary splits totals by currency with SUMIF
        summary, _ = self.sheet("Summary")
        by = {c[2]: c[1] for c in summary.values() if c[2]}
        self.assertEqual(by[f'SUMIF(\'Budget\'!${cur}$2:${cur}$4,"=USD",\'Budget\'!${low}$2:${low}$4)+SUMIF(\'Budget\'!${cur}$2:${cur}$4,"",\'Budget\'!${low}$2:${low}$4)'], "100")
        self.assertEqual(by[f'SUMIF(\'Budget\'!${cur}$2:${cur}$4,"=EUR",\'Budget\'!${low}$2:${low}$4)'], "20")
        # Single-currency budget uses plain SUM
        self.regs.joinpath("budget.yaml").write_text('budget:\n  - {id: B-001, item: Hosting, low: 100, approved: 150, status: planned}\n  - {id: B-002, item: Fee, low: 25, approved: 50, status: planned}\n', encoding="utf-8")
        self.export()
        summary, _ = self.sheet("Summary")
        sums = {c[2]: c[1] for c in summary.values() if c[2] and c[2].startswith("SUM(")}
        self.assertEqual(sums[f"SUM('Budget'!${low}$2:${low}$3)"], "125")

    def test_raci_tab_is_labelled_uppercase(self):
        self.regs.joinpath("raci.yaml").write_text('raci:\n  - {id: RC-001, deliverable: Staging, responsible: alice, accountable: sam}\n', encoding="utf-8")
        self.export()
        self.assertIn("RACI", self.tabs)
        self.assertNotIn("Raci", self.tabs)

    def test_text_in_a_number_field_stays_text(self):
        self.regs.joinpath("budget.yaml").write_text('budget:\n  - {id: B-001, item: x, low: "1,200", approved: 5, status: planned}\n', encoding="utf-8")
        self.export()
        cells, _ = self.sheet("Budget")
        self.assertEqual(cells["D2"][:2], ("inlineStr", "1,200"))
        self.assertEqual(cells["G2"][:2], ("n", "5"))

    def test_raid_tab_has_clean_type_labels(self):
        self.export()
        cells, _ = self.sheet("RAID")
        types = {cells[f"A{r}"][1] for r in range(2, 12)}
        self.assertEqual(types, {"Risk", "Assumption", "Issue", "Dependency"})
        self.assertEqual([cells[f"{c}1"][1] for c in "ABCDEF"], ["Type", "ID", "Title", "Owner", "Status", "Detail"])
        ids = {cells[f"B{r}"][1] for r in range(2, 12)}
        self.assertTrue({"R-001", "A-001", "I-001", "D-001"} <= ids)
        self.assertNotIn("A12", cells)
        dep = next(r for r in range(2, 12) if cells[f"B{r}"][1] == "D-001")
        self.assertEqual(cells[f"A{dep}"][1], "Dependency")  # the entry's own `type` field must not leak in

    def test_column_widths_are_clamped(self):
        self.regs.joinpath("tasks.yaml").write_text('tasks:\n  - {id: T-1, title: "' + "x" * 500 + '", status: done}\n', encoding="utf-8")
        self.export()
        _, root = self.sheet("Tasks")
        widths = [float(c.get("width")) for c in root.iter(M + "col")]
        self.assertTrue(all(8 <= w <= 60 for w in widths), widths)
        self.assertEqual(max(widths), 60)
        self.assertEqual(widths[0], 8)  # "id" and "T-1" are short

    def test_header_is_bold_frozen_and_filtered(self):
        self.export()
        cells, root = self.sheet("Tasks")
        a1 = root.find(f".//{M}c[@r='A1']")
        self.assertEqual(a1.get("s"), "1")
        pane = root.find(f".//{M}pane")
        self.assertEqual((pane.get("ySplit"), pane.get("state")), ("1", "frozen"))
        self.assertTrue(root.find(M + "autoFilter").get("ref").startswith("A1:"))
        order = [c.tag.replace(M, "") for c in root]
        self.assertLess(order.index("sheetData"), order.index("autoFilter"))

    def test_summary_formulas_carry_the_right_values(self):
        self.export()
        cells, _ = self.sheet("Summary")
        by = {c[2]: c[1] for c in cells.values() if c[2]}
        status = self.col("Tasks", "status")
        self.assertEqual(by[f"COUNTIF('Tasks'!${status}$2:${status}$5,\"=done\")"], "1")
        self.assertEqual(by["COUNTA('Tasks'!$A$2:$A$5)"], "4")
        self.assertEqual(by["COUNTA('RAID'!$A$2:$A$11)"], "10")

    def test_unicode_and_xml_unsafe_characters(self):
        self.regs.joinpath("tasks.yaml").write_text('tasks:\n  - {id: T-001, title: "مراجعة <b> & \\x07 \\n x", status: done}\n', encoding="utf-8")
        self.export()
        cells, _ = self.sheet("Tasks")
        self.assertEqual(cells["B2"][1], "مراجعة <b> &  \n x")

    def test_same_registers_same_bytes(self):
        self.export()
        first = self.book.read_bytes()
        self.export()
        self.assertEqual(self.book.read_bytes(), first)

    def test_unlisted_workbook_is_not_overwritten(self):
        self.book.parent.mkdir()
        self.book.write_bytes(b"mine")
        self.assertEqual(run(self.root, "--xlsx")[0], 2)
        self.assertEqual(self.book.read_bytes(), b"mine")
        self.assertEqual(sorted(p.name for p in self.book.parent.iterdir()), ["workbook.xlsx"])

    def test_libreoffice_reads_it_when_installed(self):
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            self.skipTest("LibreOffice not installed")
        self.export()
        out = self.root.parent / "lo"
        p = subprocess.run([soffice, "--headless", "--convert-to", "csv", str(self.book), "--outdir", str(out)], capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Tasks by status", (out / "workbook.csv").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
