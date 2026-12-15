#!/usr/bin/env python3
"""Export the registers as CSV files or one XLSX workbook (generated views, never the truth).

Usage:
    python3 export.py --csv [--register NAME] [--out DIR] [--project ROOT]
    python3 export.py --xlsx [--out DIR] [--project ROOT]

--csv writes one UTF-8 file with a byte order mark (BOM) per existing register, <register file name>.csv, with the
columns of `registers.<name>.fields`; a list or map becomes one cell of text. --xlsx writes workbook.xlsx with the
tabs Summary (formulas), Tasks, Milestones, RAID (risks, assumptions, issues and dependencies, with a Type column),
Budget, and one tab per other non-empty register. Number fields (`numbers`) are real numbers, so SUM works; all text
is stored as text, never as a formula. Text a spreadsheet would run as a formula (starts with = + - @ tab or CR) gets
a leading apostrophe in the CSV. Edits made in a spreadsheet never flow back by themselves (SKILL.md, Working rules).
Files go to --out (default `paths.exports`, inside the project). `<out>/.generated` lists the files this script made, one
base name per line: only those are overwritten. A file not on the list, a symlink, or an unsafe list entry stops the
run with exit 2 before anything is written. Nothing is ever deleted.
Exit codes: 0 done, 2 usage error, a refused path or file, or a register that is not valid YAML.
"""
import argparse
import csv
import io
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402

MANIFEST = ".generated"
RAID = (("risks", "Risk"), ("assumptions", "Assumption"), ("issues", "Issue"), ("dependencies", "Dependency"))
TABS = (("tasks", "Tasks"), ("milestones", "Milestones"), ("raid", "RAID"), ("budget", "Budget"))
TAB_LABELS = {"raci": "RACI"}
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XML_BAD = dict.fromkeys((*range(0x00, 0x09), 0x0B, 0x0C, *range(0x0E, 0x20), 0xFFFE, 0xFFFF))  # characters XML 1.0 cannot hold


def flat(v):
    """A value as plain text for one cell: lists joined with commas, maps as `key: value` pairs, no Markdown escaping."""
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(flat(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(f"{k}: {flat(x)}" for k, x in v.items())
    return str(v).lower() if isinstance(v, bool) else str(v)


def csv_safe(s):
    """Text a spreadsheet would run as a formula gets a leading apostrophe (as team_review.py does)."""
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def safe_name(name):
    """True for a bare file name: no separator, no `..`, not hidden."""
    return bool(name) and name == Path(name).name and "/" not in name and "\\" not in name and not name.startswith(".") and "\x00" not in name


def read_manifest(out):
    """The base names `<out>/.generated` lists. Exits 2 on an unsafe entry or a manifest that is a symlink or not a file."""
    f = out / MANIFEST
    if f.is_symlink() or (f.exists() and not f.is_file()):
        fail(f"{f}: must be a plain file")
    if not f.exists():
        return []
    names = [ln for ln in pc.read(f).splitlines() if ln.strip()]
    for n in names:
        if not safe_name(n) or (out / n).is_symlink():
            fail(f"{f}: unsafe entry {n!r}; fix or delete the list by hand")
    return names


def put(path, data):
    """Write bytes through a temp file in the same folder."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".export-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_all(out, files):
    """Write {name: bytes} into out after checking every target, and add the names to the manifest. Exits 2 before writing anything on a refusal."""
    listed = read_manifest(out)
    for n in files:
        t = out / n
        if not safe_name(n) or t.is_symlink() or (t.exists() and (n not in listed or not t.is_file())):
            fail(f"{out / n}: exists and was not made by this script (not in {MANIFEST}); move it or pick another --out")
    out.mkdir(parents=True, exist_ok=True)
    for n, data in files.items():
        put(out / n, data)
    put(out / MANIFEST, ("\n".join(listed + [n for n in files if n not in listed]) + "\n").encode("utf-8"))


def table(cfg, name, rows):
    """(header, rows of values) for one register: its `fields`, then the entries' values (numbers stay numbers in `numbers` fields)."""
    reg = cfg["registers"][name]
    head = list(reg.get("fields") or [])
    nums = set(reg.get("numbers") or [])
    return head, [[e.get(f) if f in nums and pc.is_number(e.get(f)) else flat(e.get(f)) for f in head] for e in rows if isinstance(e, dict)]


def csv_bytes(head, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(head)
    w.writerows([csv_safe(v) if isinstance(v, str) else v for v in r] for r in rows)
    return buf.getvalue().encode("utf-8-sig")


# ---- XLSX ----

def col(i):
    """Column letters for a 0-based index (0 -> A, 26 -> AA)."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def xml(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, {k.replace("_", ":") if k.startswith("xml_") else k: str(v) for k, v in attrs.items()})
    if text is not None:
        el.text = text
    return el


def sheet_xml(head, rows, formulas=()):
    """One worksheet. Text is `inlineStr`, numbers `n`; row 1 is a bold, frozen, filtered header. `formulas`: (row, col, formula, value) cells."""
    ws = ET.Element("worksheet", {"xmlns": NS})
    widths = [max([len(str(h))] + [max(map(len, str(r[i]).split("\n"))) for r in rows if i < len(r)]) for i, h in enumerate(head)]
    last = col(max(len(head), 1) - 1)
    sub(ws, "dimension", ref=f"A1:{last}{len(rows) + 1}")
    views = sub(ws, "sheetViews")
    view = sub(views, "sheetView", workbookViewId="0")
    sub(view, "pane", ySplit="1", topLeftCell="A2", activePane="bottomLeft", state="frozen")
    sub(view, "selection", pane="bottomLeft")
    sub(ws, "sheetFormatPr", defaultRowHeight="15")
    cols = sub(ws, "cols")
    for i, w in enumerate(widths):
        sub(cols, "col", min=i + 1, max=i + 1, width=min(max(w + 2, 8), 60), customWidth="1")
    data = sub(ws, "sheetData")
    extra = {(r, c): (f, v) for r, c, f, v in formulas}

    def put_cell(row, r, c, v, style=None):
        ref = f"{col(c)}{r}"
        if (r, c) in extra:
            f, val = extra[r, c]
            cell = sub(row, "c", r=ref, t="n")
            sub(cell, "f", f)
            sub(cell, "v", str(val))
        elif pc.is_number(v):
            cell = sub(row, "c", r=ref, t="n")
            sub(cell, "v", repr(v) if isinstance(v, float) else str(v))
        elif v not in ("", None):
            cell = sub(row, "c", r=ref, t="inlineStr", **({"s": style} if style else {}))
            sub(sub(cell, "is"), "t", str(v).translate(XML_BAD), xml_space="preserve")

    for n, vals in enumerate([head] + rows, 1):
        row = sub(data, "row", r=n)
        for c, v in enumerate(vals):
            put_cell(row, n, c, v, 1 if n == 1 else None)
        for (r, c) in extra:
            if r == n and c >= len(vals):
                put_cell(row, r, c, None)
    sub(ws, "autoFilter", ref=f"A1:{last}{len(rows) + 1}")
    return xml(ws)


def workbook_parts(sheets):
    """Every part of the package as {path: bytes}. `sheets`: [(tab name, worksheet bytes)]."""
    ct = ET.Element("Types", {"xmlns": "http://schemas.openxmlformats.org/package/2006/content-types"})
    sub(ct, "Default", Extension="rels", ContentType="application/vnd.openxmlformats-package.relationships+xml")
    sub(ct, "Default", Extension="xml", ContentType="application/xml")
    sub(ct, "Override", PartName="/xl/workbook.xml", ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml")
    sub(ct, "Override", PartName="/xl/styles.xml", ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml")
    pkg = "http://schemas.openxmlformats.org/package/2006/relationships"
    rels = ET.Element("Relationships", {"xmlns": pkg})
    sub(rels, "Relationship", Id="rId1", Type=f"{REL}/officeDocument", Target="xl/workbook.xml")
    wb = ET.Element("workbook", {"xmlns": NS, "xmlns:r": REL})
    tabs = sub(wb, "sheets")
    wrels = ET.Element("Relationships", {"xmlns": pkg})
    parts = {}
    for i, (name, data) in enumerate(sheets, 1):
        sub(ct, "Override", PartName=f"/xl/worksheets/sheet{i}.xml", ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
        sub(tabs, "sheet", name=name, sheetId=i, **{"r:id": f"rId{i}"})
        sub(wrels, "Relationship", Id=f"rId{i}", Type=f"{REL}/worksheet", Target=f"worksheets/sheet{i}.xml")
        parts[f"xl/worksheets/sheet{i}.xml"] = data
    sub(wrels, "Relationship", Id=f"rId{len(sheets) + 1}", Type=f"{REL}/styles", Target="styles.xml")
    sub(wb, "calcPr", fullCalcOnLoad="1")
    st = ET.Element("styleSheet", {"xmlns": NS})
    fonts = sub(st, "fonts", count=2)
    sub(sub(fonts, "font"), "sz", val="11")
    sub(sub(fonts, "font"), "b")
    sub(sub(st, "fills", count=1), "fill").append(ET.Element("patternFill", {"patternType": "none"}))
    sub(sub(sub(st, "borders", count=1), "border"), "left")
    sub(sub(st, "cellStyleXfs", count=1), "xf", numFmtId=0, fontId=0, fillId=0, borderId=0)
    xfs = sub(st, "cellXfs", count=2)
    sub(xfs, "xf", numFmtId=0, fontId=0, fillId=0, borderId=0, xfId=0)
    sub(xfs, "xf", numFmtId=0, fontId=1, fillId=0, borderId=0, xfId=0, applyFont="1")
    parts.update({"[Content_Types].xml": xml(ct), "_rels/.rels": xml(rels), "xl/workbook.xml": xml(wb),
                  "xl/_rels/workbook.xml.rels": xml(wrels), "xl/styles.xml": xml(st)})
    return parts


def tab_name(label, used):
    """A valid, unique tab name: at most 31 characters, none of []:*?/\\ ."""
    base = re.sub(r"[\[\]:*?/\\]", "-", label).strip("'")[:31] or "Sheet"
    n, name = 1, base
    while name.lower() in used:
        n += 1
        name = f"{base[:28]}-{n}"
    used.add(name.lower())
    return name


def crit(s):
    """A COUNTIF criterion that matches the text exactly: `=` first, wildcard characters escaped, quotes doubled."""
    return '"=' + re.sub(r"([~*?])", r"~\1", s).replace('"', '""') + '"'


def summary(cfg, tabs, data):
    """(header, rows, formulas) of the Summary tab. Counts and sums are formulas over the other tabs, with the cached value beside them."""
    rows, forms = [], []

    def add(label, formula=None, value=None):
        rows.append([label])
        if formula:
            forms.append((len(rows) + 1, 1, formula, value))

    def rng(tab, c, n):
        return f"'{tab}'!${col(c)}$2:${col(c)}${max(n + 1, 2)}"

    if "tasks" in data:
        head, body = data["tasks"]
        if "status" in head:
            c = head.index("status")
            add("Tasks by status")
            for s in cfg["vocab"].get(cfg["registers"]["tasks"].get("enums", {}).get("status"), []) or []:
                add(f"  {s}", f"COUNTIF({rng(tabs['tasks'], c, len(body))},{crit(str(s))})", sum(r[c] == str(s) for r in body))
    add("Entries per tab")
    for key, (head, body) in data.items():
        add(f"  {tabs[key]}", f"COUNTA({rng(tabs[key], 0, len(body))})", sum(1 for r in body if r and r[0] not in ("", None)))
    if "budget" in data:
        head, body = data["budget"]
        nums = [f for f in cfg["registers"]["budget"].get("numbers") or [] if f in head and f != "rate"]
        default_cur = str((cfg.get("project") or {}).get("currency") or "").strip()
        cc = head.index("currency") if "currency" in head else None
        raw_curs = [str(r[cc]).strip() if cc is not None and r[cc] not in ("", None) else "" for r in body]
        eff_curs = [c or default_cur for c in raw_curs]
        distinct = sorted({c for c in eff_curs if c})
        if default_cur in distinct:
            distinct = [default_cur] + [c for c in distinct if c != default_cur]
        has_blank = any(c == "" for c in eff_curs)
        multi = cc is not None and (len(distinct) > 1 or (len(distinct) == 1 and has_blank))
        if multi:
            add("Budget totals (by currency)")
            cur_rng = rng(tabs["budget"], cc, len(body))
            for cur in distinct:
                for f in nums:
                    c = head.index(f)
                    val_rng = rng(tabs["budget"], c, len(body))
                    form = f"SUMIF({cur_rng},{crit(cur)},{val_rng})"
                    if cur == default_cur:
                        form += f'+SUMIF({cur_rng},"",{val_rng})'
                    add(f"  {f} ({cur})", form, sum(r[c] for r, e in zip(body, eff_curs) if e == cur and pc.is_number(r[c])))
            if has_blank:
                for f in nums:
                    c = head.index(f)
                    val_rng = rng(tabs["budget"], c, len(body))
                    add(f"  {f} (no currency)", f'SUMIF({cur_rng},"",{val_rng})', sum(r[c] for r, e in zip(body, eff_curs) if e == "" and pc.is_number(r[c])))
        else:
            add(f"Budget totals ({distinct[0]})" if distinct else "Budget totals")
            for f in nums:
                c = head.index(f)
                add(f"  {f}", f"SUM({rng(tabs['budget'], c, len(body))})", sum(r[c] for r in body if pc.is_number(r[c])))
    return ["Item", "Value"], rows, forms


def raid_table(root, cfg):
    """Risks, assumptions, issues and dependencies in one table; Type comes from the register, never from an entry's own `type` field."""
    body = []
    for n, label in RAID:
        for e in pc.load_register(root, cfg, n) if n in cfg["registers"] else []:
            if isinstance(e, dict):
                detail = e.get("description") or (f"{flat(e.get('from'))} -> {flat(e.get('to'))}" if n == "dependencies" else "")
                body.append([label, flat(e.get("id")), flat(e.get("title") or e.get("text")), flat(e.get("owner")), flat(e.get("status")), flat(detail)])
    return ["Type", "ID", "Title", "Owner", "Status", "Detail"], body


def build_xlsx(root, cfg):
    """The workbook as bytes."""
    data, labels = {}, {}
    for key, tab in TABS:
        if key != "raid" and key in cfg["registers"]:
            data[key] = table(cfg, key, pc.load_register(root, cfg, key))
        elif key == "raid" and any(n in cfg["registers"] for n, _ in RAID):
            data[key] = raid_table(root, cfg)
        if key in data:
            labels[key] = tab
    taken = {n for n, _ in RAID} | {k for k, _ in TABS}
    for name in cfg["registers"]:
        if name not in taken:
            head, body = table(cfg, name, pc.load_register(root, cfg, name))
            if body:
                data[name] = (head, body)
                labels[name] = TAB_LABELS.get(name, name.replace("_", " ").replace("-", " ").title())
    used = {"summary"}
    tabs = {k: tab_name(v, used) for k, v in labels.items()}
    head, body, forms = summary(cfg, tabs, data)
    sheets = [("Summary", sheet_xml(head, body, forms))]
    sheets += [(tabs[k], sheet_xml(*data[k])) for k in data]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, blob in sorted(workbook_parts(sheets).items(), key=lambda kv: kv[0] != "[Content_Types].xml"):  # the content types part comes first
            z.writestr(zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0)), blob, zipfile.ZIP_DEFLATED)  # fixed date: same registers, same bytes
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--csv", action="store_true", help="one CSV file per register")
    ap.add_argument("--xlsx", action="store_true", help="one workbook.xlsx")
    ap.add_argument("--register", metavar="NAME", help="with --csv: only this register")
    ap.add_argument("--out", metavar="DIR", help="output folder inside the project (default: paths.exports)")
    args = ap.parse_args(argv)
    if not (args.csv or args.xlsx):
        ap.error("give --csv or --xlsx")
    if args.register and not args.csv:
        ap.error("--register needs --csv")
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    cfg = pc.load_config(args.project)
    if args.register and args.register not in cfg["registers"]:
        ap.error(f"unknown register: {args.register}")
    rel = args.out or cfg["paths"]["exports"]
    pc.check_inside(args.project, rel)
    out = Path(args.project) / rel
    files = {}
    if args.csv:
        for name, reg in cfg["registers"].items():
            f = Path(args.project) / cfg["paths"]["registers"] / reg["file"]
            if (args.register in (None, name)) and f.is_file():
                files[f"{Path(reg['file']).stem}.csv"] = csv_bytes(*table(cfg, name, pc.load_register(args.project, cfg, name)))
    if args.xlsx:
        files["workbook.xlsx"] = build_xlsx(args.project, cfg)
    write_all(out, files)
    for n in files:
        print(f"{rel}/{n}")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
