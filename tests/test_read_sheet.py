"""Tests for scripts/read_sheet.py on spreadsheets built in a temp folder. Run from the repo root: python3 -m unittest tests.test_read_sheet"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/pmo-docs/scripts/read_sheet.py"
FAKE = "import runpy, sys; sys.version_info = (3, 9, 0, 'final', 0); runpy.run_path(sys.argv[1], run_name='__main__')"
NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def sheet_xml(rows):
    return f'<?xml version="1.0"?><worksheet {NS}><sheetData>{rows}</sheetData></worksheet>'


def make_xlsx(path, sheets, shared=(), date1904=False):
    """sheets: {name: rows xml}. Style 1 is a built-in date format (14), style 2 a custom d-mmm-yy one, style 0 General."""
    wb = "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(sheets, 1))
    rels = "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
    styles = (f'<styleSheet {NS}><numFmts count="1"><numFmt numFmtId="164" formatCode="d\\-mmm\\-yy"/></numFmts>'
              '<cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/></cellXfs></styleSheet>')
    sst = f'<sst {NS}>' + "".join(f"<si>{s}</si>" for s in shared) + "</sst>"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", f'<workbook {NS}><workbookPr{" date1904=" + chr(34) + "1" + chr(34) if date1904 else ""}/><sheets>{wb}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f"<Relationships>{rels}</Relationships>")
        z.writestr("xl/styles.xml", styles)
        z.writestr("xl/sharedStrings.xml", sst)
        for i, rows in enumerate(sheets.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", sheet_xml(rows))


def row(n, *cells):
    return f'<row r="{n}">' + "".join(cells) + "</row>"


def s(ref, idx):
    return f'<c r="{ref}" t="s"><v>{idx}</v></c>'


def num(ref, v, style=0):
    return f'<c r="{ref}" s="{style}"><v>{v}</v></c>'


def inline(ref, text):
    return f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'


def tree_hash(root):
    h = hashlib.sha256()
    for p in sorted(Path(root).rglob("*")):
        h.update(p.relative_to(root).as_posix().encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


class ReadSheet(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)

    def run_tool(self, *args, script=SCRIPT):
        p = subprocess.run([sys.executable, "-I", str(script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
        return p.returncode, p.stdout, p.stderr

    def write(self, name, text, bom=False):
        p = self.d / name
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
        return p

    def test_csv_table_and_bom(self):
        p = self.write("a.csv", "id,title,days\nT-1,Write plan,3\nT-2,\"Fix, test\",4\n", bom=True)
        code, out, _ = self.run_tool(p)
        self.assertEqual(code, 0)
        self.assertIn("| id | title | days |", out)
        self.assertIn("| T-2 | Fix, test | 4 |", out)
        self.assertIn("rows: 2", out)
        self.assertNotIn("flag:", out)

    def test_tsv_arabic_and_pipe_escape(self):
        p = self.write("a.tsv", "المهمة\tالمالك\nكتابة|الخطة\tسارة\n")
        code, out, _ = self.run_tool(p)
        self.assertEqual(code, 0)
        self.assertIn("| المهمة | المالك |", out)
        self.assertIn("كتابة\\|الخطة", out)

    def test_bad_utf8_is_refused(self):
        p = self.d / "a.csv"
        p.write_bytes(b"a,b\n\xff\xfe,1\n")
        code, _, err = self.run_tool(p)
        self.assertEqual(code, 2)
        self.assertIn("not UTF-8", err)

    def test_malformed_values_are_flagged_not_fixed(self):
        p = self.write("a.csv", "title,due,days\na,2026-01-05,3\nb,2026-02-31,x\nc,31/31/2026,5\nd,soon,6\ne,2026-03-01,7\n")
        code, out, _ = self.run_tool(p)
        self.assertEqual(code, 0)
        self.assertIn("'2026-02-31' is not a real date", out)
        self.assertIn("'31/31/2026' is not a real date", out)
        self.assertIn("'soon' is not a date", out)
        self.assertIn("'x' is not a number", out)
        self.assertIn("| b | 2026-02-31 | x |", out)  # printed as written

    def test_blank_rows_skipped_and_max_rows(self):
        p = self.write("a.csv", "n\n1\n\n2\n3\n4\n")
        code, out, _ = self.run_tool(p, "--max-rows", "2")
        self.assertEqual(code, 0)
        self.assertIn("rows: 2 (more rows follow", out)
        self.assertNotIn("| 3 |", out)
        self.assertEqual(self.run_tool(p, "--max-rows", "0")[0], 2)

    def test_xlsx_shared_inline_numbers_dates(self):
        p = self.d / "w.xlsx"
        rows = (row(1, s("A1", 0), s("B1", 1), s("C1", 2), s("D1", 3))
                + row(2, s("A2", 4), num("B2", 46000, 1), num("C2", 2.5), inline("D2", "ok"))
                + row(3, s("A3", 5), num("B3", 45000.75, 2), num("C3", 3), '<c r="D3" t="b"><v>1</v></c>')
                + row(4, '<c r="A4" t="inlineStr"><is><r><t>Rich </t></r><r><t>text</t></r></is></c>', num("B4", 61, 1)))
        make_xlsx(p, {"Tasks": rows}, shared=["<t>title</t>", "<t>due</t>", "<t>days</t>", "<t>done</t>", "<t>مهمة</t>", '<r><t>x</t></r><rPh><t>no</t></rPh>'])
        code, out, _ = self.run_tool(p)
        self.assertEqual(code, 0, out)
        self.assertIn("sheets: Tasks", out)
        self.assertIn("| title | due | days | done |", out)
        self.assertIn("| مهمة | 2025-12-09 | 2.5 | ok |", out)
        self.assertIn("| x | 2023-03-15 18:00 | 3 | TRUE |", out)
        self.assertIn("| Rich text | 1900-03-01 |", out)
        self.assertNotIn("flag:", out)

    def test_excel_date_serials(self):
        p = self.d / "d.xlsx"
        rows = (row(1, inline("A1", "d"))
                + row(2, num("A2", 1, 1)) + row(3, num("A3", 59, 1)) + row(4, num("A4", 60, 1)) + row(5, num("A5", 45292, 1)) + row(6, num("A6", -5, 1)))
        make_xlsx(p, {"S": rows})
        code, out, _ = self.run_tool(p)
        self.assertEqual(code, 0)
        for text in ("| 1900-01-01 |", "| 1900-02-28 |", "| 2024-01-01 |"):
            self.assertIn(text, out)
        self.assertIn("A4: date serial 60", out)
        self.assertIn("A6: date serial -5 is out of range", out)
        q = self.d / "e.xlsx"
        make_xlsx(q, {"S": row(1, inline("A1", "d")) + row(2, num("A2", 0, 1))}, date1904=True)
        self.assertIn("| 1904-01-01 |", self.run_tool(q)[1])

    def test_multi_sheet_selection_and_unknown(self):
        p = self.d / "m.xlsx"
        make_xlsx(p, {"One": row(1, inline("A1", "a")) + row(2, inline("A2", "first")),
                      "Two": row(1, inline("A1", "b")) + row(2, inline("A2", "second"))})
        _, out, _ = self.run_tool(p)
        self.assertIn("sheets: One, Two", out)
        self.assertIn("| first |", out)
        _, out, _ = self.run_tool(p, "--sheet", "Two")
        self.assertIn("sheet: Two", out)
        self.assertIn("| second |", out)
        code, _, err = self.run_tool(p, "--sheet", "Nope")
        self.assertEqual(code, 2)
        self.assertIn("sheets: One, Two", err)
        self.assertEqual(self.run_tool(self.write("a.csv", "a\n1\n"), "--sheet", "X")[0], 2)

    def test_excel_error_value_flagged(self):
        p = self.d / "x.xlsx"
        make_xlsx(p, {"S": row(1, inline("A1", "v")) + row(2, '<c r="A2" t="e"><v>#DIV/0!</v></c>')})
        self.assertIn("A2: Excel error value #DIV/0!", self.run_tool(p)[1])

    def test_refused_inputs(self):
        for name, data in (("z.xlsx", b"not a zip"), ("e.xlsx", None), ("a.docx", b"x")):
            p = self.d / name
            if data is None:
                with zipfile.ZipFile(p, "w") as z:
                    z.writestr("xl/workbook.xml", '<!DOCTYPE x [<!ENTITY a "b">]><workbook/>')
            else:
                p.write_bytes(data)
            code, _, err = self.run_tool(p)
            self.assertEqual(code, 2, name)
            self.assertIn("ERROR", err)
        self.assertEqual(self.run_tool(self.d / "missing.csv")[0], 2)

    def test_zip_bomb_part_is_refused(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("rs", SCRIPT)
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(SCRIPT.parent))
        rs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rs)
        rs.MAX_PART = 1000
        p = self.d / "b.xlsx"
        make_xlsx(p, {"S": row(1, inline("A1", "x" * 5000))})
        with zipfile.ZipFile(p) as z, self.assertRaises(rs.Refused):
            rs.read_part(z, "xl/worksheets/sheet1.xml")

    def test_project_boundary(self):
        proj, other = self.d / "proj", self.d / "other"
        proj.mkdir()
        other.mkdir()
        (proj / "in.csv").write_text("a\n1\n", encoding="utf-8")
        (other / "out.csv").write_text("a\n1\n", encoding="utf-8")
        (proj / "link.csv").symlink_to(other / "out.csv")
        self.assertEqual(self.run_tool(proj / "in.csv", "--project", proj)[0], 0)
        for f in (other / "out.csv", proj / "link.csv", proj / ".." / "other" / "out.csv"):
            code, _, err = self.run_tool(f, "--project", proj)
            self.assertEqual(code, 2, f)
            self.assertIn("must stay inside the project", err)
        self.assertEqual(self.run_tool(other / "out.csv")[0], 0)  # no --project: any path

    def test_reads_write_nothing(self):
        make_xlsx(self.d / "w.xlsx", {"S": row(1, inline("A1", "h")) + row(2, inline("A2", "v"))})
        self.write("a.csv", "a,b\n1,2\n")
        before = tree_hash(self.d)
        for f in ("w.xlsx", "a.csv"):
            self.assertEqual(self.run_tool(self.d / f, "--project", self.d)[0], 0)
        self.assertEqual(tree_hash(self.d), before)

    def test_help_and_python_guard(self):
        code, out, _ = self.run_tool("--help")
        self.assertEqual(code, 0)
        self.assertIn("usage", out.lower())
        self.assertIn("Exit codes", out)
        p = subprocess.run([sys.executable, "-c", FAKE, str(SCRIPT), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("needs Python 3.10 or newer (this is 3.9)", p.stderr)


if __name__ == "__main__":
    unittest.main()
