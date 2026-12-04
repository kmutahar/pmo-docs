#!/usr/bin/env python3
"""Write the registers as read-only CSV or workbook views.

    python3 export.py --csv [--project DIR] [--register NAME] [--out DIR]
    python3 export.py --xlsx [--project DIR] [--out DIR]

Registers stay the source of truth; the outputs are read-only views. `--csv` writes
one UTF-8-with-BOM file per register (`<register>.csv`), fields in
`registers.<name>.fields` order with list and map values joined with `; `. `--xlsx`
writes one formatted workbook (`workbook.xlsx`) with a Summary tab (COUNTIF and SUM
formulas), Tasks, Milestones, RAID (risks, assumptions, issues, dependencies), Budget
and the optional registers that exist (roster, requirements, tests, environments,
permissions, facts). Both use only the standard library: `csv` and, for the workbook,
`zipfile` and `xml.etree.ElementTree`. The script records every file it writes in a
`.generated` manifest and only ever overwrites or removes files listed there, so a
hand-made file in the output folder is left alone. The output folder defaults to
`paths.exports` (default `pmo/exports`) and must stay inside the project.

Exit codes: 0 views written, 1 register validation errors, 2 usage, missing project
folder, a path outside the project, or an unwritable output folder.
"""
import argparse
import csv
import datetime
import io
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402

MANIFEST = ".generated"
WORKBOOK = "workbook.xlsx"
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"

# Tabs of the workbook. RAID is one tab made of four sections; the rest map 1:1.
RAID = ("risks", "assumptions", "issues", "dependencies")
OPTIONAL = ("roster", "requirements", "tests", "environments", "permissions", "facts")
TAB_NAMES = {"risks": "Risks", "assumptions": "Assumptions", "issues": "Issues",
             "dependencies": "Dependencies", "roster": "Stakeholders", "facts": "Facts",
             "requirements": "Requirements", "tests": "Tests", "environments": "Environments",
             "permissions": "Permissions", "tasks": "Tasks", "milestones": "Milestones",
             "budget": "Budget"}


def col_letter(n):
    """1 -> A, 27 -> AA: a zero-safe spreadsheet column letter."""
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def clean(v):
    """One cell value as text: lists/maps joined, no control characters, no newlines."""
    s = pc.cell(v)
    return "".join(c for c in " ".join(s.split()) if c >= " ")


def cell_xml(row_no, col_no, value, formula=None, style=None):
    """An inline-string or formula cell. `inlineStr` needs no sharedStrings part."""
    ref = f"{col_letter(col_no)}{row_no}"
    attrs = {"r": ref}
    if formula is not None:
        attrs["t"] = "n"
    else:
        # OOXML requires t="inlineStr"; without it a reader treats <is> as a
        # numeric cell and silently shows an empty cell.
        attrs["t"] = "inlineStr"
    if style:
        attrs["s"] = str(style)
    c = ET.Element("c", attrs)
    if formula is not None:
        f = ET.SubElement(c, "f")
        f.text = formula
        v = ET.SubElement(c, "v")
        v.text = "0"  # a cached value; the spreadsheet recomputes on open
    else:
        t = ET.SubElement(ET.SubElement(c, "is"), "t")
        t.text = clean(value)
    return c


def sheet_xml(rows, widths=None, freeze=True, autofilter=True):
    """One worksheet: cells as inline strings, frozen header row, auto-filter, column widths."""
    ws = ET.Element(f"{{{NS}}}worksheet")
    views = ET.SubElement(ws, f"{{{NS}}}sheetViews")
    sv = ET.SubElement(views, f"{{{NS}}}sheetView", {"workbookViewId": "0"})
    if freeze and rows:
        ET.SubElement(sv, f"{{{NS}}}pane", {"ySplit": "1", "topLeftCell": "A2",
                                            "activePane": "bottomLeft", "state": "frozen"})
        ET.SubElement(sv, f"{{{NS}}}selection", {"pane": "bottomLeft", "activeCell": "A2", "sqref": "A2"})
    if widths:
        cols = ET.SubElement(ws, f"{{{NS}}}cols")
        for i, w in enumerate(widths, 1):
            ET.SubElement(cols, f"{{{NS}}}col", {"min": str(i), "max": str(i),
                                                 "width": str(w), "customWidth": "1"})
    data = ET.SubElement(ws, f"{{{NS}}}sheetData")
    for r, cells in enumerate(rows, 1):
        row = ET.SubElement(data, f"{{{NS}}}row", {"r": str(r)})
        for c, val in enumerate(cells, 1):
            is_formula = isinstance(val, str) and val.startswith("=")
            row.append(cell_xml(r, c, None if is_formula else val,
                                formula=val[1:] if is_formula else None,
                                style=1 if r == 1 else None))
    if autofilter and len(rows) > 1:
        ET.SubElement(ws, f"{{{NS}}}autoFilter", {"ref": f"A1:{col_letter(len(rows[0]))}{len(rows)}"})
    return ws


def table(name, entries):
    """Header and rows of one register, with the same field order as the CSV view."""
    fields = list((name and name.get("fields")) or [])
    return [fields] + [[e.get(f) for f in fields] for e in entries]


def summary_rows(data, cfg):
    """Summary tab: project facts plus COUNTIF by task status and SUM over the budget."""
    rows = [["Summary", "Value"]]
    proj = cfg.get("project") or {}
    rows += [["Project", clean(proj.get("name"))],
             ["Manager", clean(proj.get("manager"))],
             ["Generated", datetime.date.today().isoformat()],
             ["Source", "Registers (read-only view)"], []]
    tasks = data.get("tasks") or []
    if tasks:
        tf = list(cfg["registers"]["tasks"].get("fields") or [])
        status_col = col_letter(tf.index("status") + 1) if "status" in tf else None
        rows.append(["Tasks by status", "Count"])
        if status_col:
            enum = cfg["registers"]["tasks"].get("enums", {}).get("status")
            vocab = cfg.get("vocab", {}).get(enum, []) if isinstance(enum, str) else []
            values = vocab or sorted({str(e.get("status", "")) for e in tasks if e.get("status")})
            for status in values:
                rows.append([status, f"=COUNTIF(Tasks!{status_col}2:{status_col}{len(tasks) + 1},\"{status}\")"])
        rows.append(["Tasks total", f"=COUNTA(Tasks!A2:A{len(tasks) + 1})"])
        rows.append([])
    budget = data.get("budget") or []
    if budget:
        bf = list(cfg["registers"]["budget"].get("fields") or [])
        rows.append(["Budget", "Total"])
        for key in ("low", "medium", "high"):
            if key in bf:
                col = col_letter(bf.index(key) + 1)
                rows.append([key, f"=SUM(Budget!{col}2:{col}{len(budget) + 1})"])
        rows.append([])
    return rows


def workbook_bytes(data, cfg, root):
    """A minimal, valid .xlsx package built with zipfile and ElementTree only."""
    tabs = []  # (name, rows)
    tabs.append(("Summary", summary_rows(data, cfg)))
    for name in ("tasks", "milestones", "budget"):
        if name in data:
            tabs.append((TAB_NAMES[name], table(cfg["registers"][name], data[name])))
    raid_header = ["Type", "ID", "Title / text", "Status", "Owner", "Date", "Detail"]
    raid = [raid_header]
    for name in RAID:
        fields = list(cfg["registers"].get(name, {}).get("fields") or [])
        for e in data.get(name, []):
            def pick(*keys):
                return next((e.get(k) for k in keys if k in fields and e.get(k) not in (None, "")), "")
            raid.append([name.rstrip("s").capitalize(), pick("id"), pick("title", "text"),
                         pick("status"), pick("owner"), pick("raised", "validate_by", "due"),
                         pick("description", "mitigation")])
    if len(raid) > 1:
        tabs.append(("RAID", raid))
    for name in OPTIONAL:
        if name in data:
            tabs.append((TAB_NAMES[name], table(cfg["registers"][name], data[name])))

    ns = f'xmlns="{NS}"'
    relroot = f'xmlns="{PKG_REL}"'
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(len(tabs)):
        ct.append(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    ct.append('</Types>')

    root_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                 f'<Relationships {relroot}>',
                 f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>',
                 '</Relationships>']
    wb = [f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          f'<workbook {ns} xmlns:r="{REL}"><sheets>']
    wb_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
               f'<Relationships {relroot}>']
    for i, (name, _) in enumerate(tabs, 1):
        wb.append(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>')
    wb.append('</sheets></workbook>')
    wb_rels.append(f'<Relationship Id="rId{len(tabs) + 1}" Type="{REL}/styles" Target="styles.xml"/>')
    wb_rels.append('</Relationships>')

    styles = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              f'<styleSheet {ns}>',
              '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>',
              '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>',
              '<fills count="2"><fill><patternFill patternType="none"/></fill>',
              '<fill><patternFill patternType="gray125"/></fill></fills>',
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>',
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>',
              '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>',
              '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>',
              '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>',
              '</styleSheet>']

    ET.register_namespace("", NS)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        def put(path, text):
            z.writestr(path, text if isinstance(text, bytes) else text.encode("utf-8"))
        put("[Content_Types].xml", "\n".join(ct))
        put("_rels/.rels", "\n".join(root_rels))
        put("xl/workbook.xml", "\n".join(wb))
        put("xl/_rels/workbook.xml.rels", "\n".join(wb_rels))
        put("xl/styles.xml", "\n".join(styles))
        for i, (_, rows) in enumerate(tabs, 1):
            widths = [min(max(len(str(r[0] or "")) + 3 for r in rows if r), 60) if rows else 12
                      for _ in rows[0]] if rows else []
            put(f"xl/worksheets/sheet{i}.xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' +
                ET.tostring(sheet_xml(rows, widths), encoding="unicode"))
    return out.getvalue()


def output_dir(root, cfg, out):
    """Relative output folder from --out or paths.exports, checked to stay inside the project."""
    rel = out if out is not None else cfg["paths"]["exports"]
    pc.check_inside(root, rel)
    return rel


def csv_bytes(spec, entries):
    """One CSV view as UTF-8 bytes with a BOM. `spec` is the register's config map."""
    fields = list(spec.get("fields") or [])
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(fields)
    for entry in entries:
        w.writerow([pc.cell(entry.get(f)) for f in fields])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def read_manifest(folder):
    """File names this script generated, from `.generated`; an absent or bad file means none."""
    try:
        text = pc.read(folder / MANIFEST)
    except (OSError, UnicodeDecodeError):
        return []
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def write_manifest(folder, names):
    pc.write(folder / MANIFEST, "".join(f"{n}\n" for n in names))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--csv", action="store_true", help="write one CSV file per register")
    ap.add_argument("--xlsx", action="store_true", help="write one formatted workbook")
    ap.add_argument("--register", help="only this register (--csv only; default: all that exist)")
    ap.add_argument("--out", help="output folder relative to the project (default: paths.exports)")
    args = ap.parse_args(argv)
    if args.csv == args.xlsx:
        ap.error("exactly one mode is required: --csv or --xlsx")
    if args.xlsx and args.register:
        ap.error("--register applies to --csv only (the workbook has its own tabs)")
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    root = args.project
    cfg = pc.load_config(root)
    if bad := render_views.config_errors(cfg, root=root):
        print("\n".join("ERROR " + e for e in bad))
        return 2
    if args.register is not None and args.register not in cfg["registers"]:
        ap.error(f"unknown register: {args.register}")
    rel = output_dir(root, cfg, args.out)
    folder = Path(root) / rel

    data, errors = render_views.read_registers(root, cfg)
    errors += render_views.validate(data, cfg, root=root)
    if errors:
        for e in errors:
            print("ERROR", e)
        return 1

    old = read_manifest(folder)
    if args.xlsx:
        outputs = {WORKBOOK: workbook_bytes(data, cfg, root)}
        # The workbook lives beside the CSV views; keep those manifest entries.
        keep = [n for n in old if n.endswith(".csv")]
    else:
        names = [n for n in cfg["registers"] if n in data]
        if args.register is not None:
            names = [args.register] if args.register in data else []
        outputs = {f"{name}.csv": csv_bytes(cfg["registers"][name], data[name]) for name in names}
        # A --register run keeps the other registers' entries; --csv keeps the workbook.
        keep = [n for n in old if n == WORKBOOK or (args.register is not None and n.endswith(".csv") and n != f"{args.register}.csv")]
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"ERROR cannot write the export folder {rel}: {e}", file=sys.stderr)
        return 2
    for n in old:
        if n not in outputs and n not in keep:
            try:
                (folder / n).unlink(missing_ok=True)
            except OSError as e:
                print(f"ERROR cannot remove {rel}/{n}: {e}", file=sys.stderr)
                return 2
    for n, content in outputs.items():
        try:
            pc.check_inside(root, f"{rel}/{n}")
            (folder / n).write_bytes(content)
        except OSError as e:
            print(f"ERROR cannot write {rel}/{n}: {e}", file=sys.stderr)
            return 2
    write_manifest(folder, keep + sorted(outputs))
    kind = "workbook" if args.xlsx else "CSV views"
    print(f"wrote {len(outputs)} {kind} to {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
