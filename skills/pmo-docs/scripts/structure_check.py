#!/usr/bin/env python3
"""Check that documents keep the structure of their template (the template is the contract).

Usage:
    python3 structure_check.py [--project ROOT] [--suggest] [--dashes] [FILE ...]   # default: every .md under paths.documents

--suggest also prints, per file, a `hint` line for each missing template heading (in template order), naming an unexpected
heading of the same level at the same position as a likely rename. It writes nothing and does not change the exit code.

Translations (front matter `translation_of`) are checked lightly: keys, title, placeholders, comments, duplicate IDs; parity_check compares their structure.

A document's type is its front-matter `type`. The template is found like `where.py` does it
(pmo/templates/<name> in the project wins over the skill's default), and the checks come from
that template only, never from the draft.

Always checked, from the template:
  ERROR  front-matter key missing (except `checks`), or `type` unknown; front matter not valid YAML
  ERROR  a required heading is missing or out of order (the `#` title is free; a heading that
         starts with {{x}} is an optional repeatable slot; {{x}} inside other words matches any words)
  ERROR  a table's columns differ from the template's table in that section
  ERROR  an unreplaced {{placeholder}}, or an HTML comment in a document whose status is not draft
  ERROR  the same ID (T-001) twice in one table
  WARN   a missing heading, a table-column mismatch, or a check naming a missing section, in a document whose template_version is lower than the template's
  WARN   no front matter; template_version missing or different; extra `##` sections; empty table; an HTML comment in a draft

Declared checks: the template's front matter may carry a `checks:` list. A section is named by its
heading text (case-insensitive, no markup); it covers the heading and everything below it. A check
that names a section the document lacks FAILS (so a renamed heading is caught). A row whose only
filled cell is "None" is exempt. Kinds:

  - kind: required_cells          # these columns must be filled in every row of the section's tables
    section: Risks
    columns: [Owner, Status]

  - kind: equal_count             # table rows in one section == headings of one level in another
    rows_in: Decision index
    headings_in: Decisions
    level: 3                      # number of '#'

  - kind: listed_have_sections    # each first-column entry of the list has a heading (prefix match)
    listed_in: Risks at a glance
    sections_in: Risks
    level: 3

  - kind: listed_have_rows      # each list item in listed_in that names an id of the register has its leading WBS number
    listed_in: WBS tree         # in the first column of a table row in rows_in; `register` is a register name, its id
    register: goals             # prefix comes from the config (a template line `- 1.2 Title (GL-001)`)
    rows_in: WBS dictionary

  - kind: raci                  # every non-None row has valid R/A/C/I cells, exactly one A and at least one R
    section: Matrix

`--dashes` instead reports look-alike dashes (en dash, em dash, minus sign) inside ids such as T-014, as
`file:line: look-alike dash in <id>, use -`; text in fenced code is skipped.

Exit codes: 0 clean (warnings allowed), 1 findings, 2 usage (including a project folder that does not exist).
"""
import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402


FENCE = re.compile(r"^ {0,3}(```|~~~).*?^ {0,3}\1[^\n]*$", re.S | re.M)


def strip_fences(text):
    return FENCE.sub("", text)


def sections(body):
    """[(level, title, text until the next heading)] in order; code fences and HTML comments ignored."""
    body = re.sub(r"<!--.*?-->", "", strip_fences(body), flags=re.S)
    out = []
    for line in body.splitlines():
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            title = re.sub(r"\s+#+\s*$", "", m.group(2))
            out.append([len(m.group(1)), title, []])
        elif out:
            out[-1][2].append(line)
    return [(lv, t, "\n".join(txt)) for lv, t, txt in out]


def row_cells(line):
    s = line.strip()[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def tables(text):
    """[(header cells, [row cells])] for every Markdown table in text."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, i = row_cells(lines[i]), [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(row_cells(lines[i]))
                i += 1
            out.append((head, rows))
        else:
            i += 1
    return out


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[`*_]", "", unicodedata.normalize("NFC", s))).strip().lower()


def is_none_row(row, none_words=None):
    full = [c for c in row if c]
    allowed = {"none"} | ({norm(w) for w in none_words if w} if none_words else set())
    return len(full) == 1 and norm(full[0].strip("_*. ")) in allowed


def heading_rx(title):
    """Regex for a template heading; each {{x}} matches any words."""
    parts = re.split(r"\{\{.*?\}\}", norm(title))
    return re.compile(r"\A" + ".+".join(re.escape(p) for p in parts) + r"\Z")


def is_slot(title):
    bare = re.sub(r"\{\{.*?\}\}", "", title)
    return title.strip().startswith(("{{", "`{{")) or not re.search(r"\w", bare)


def span(dsec, name):
    """The named section and the sections below it, or None when the document has no such heading."""
    for i, (lv, t, _) in enumerate(dsec):
        if norm(t) == norm(name):
            j = i + 1
            while j < len(dsec) and dsec[j][0] > lv:
                j += 1
            return dsec[i:j]
    return None


def data_rows(sp, none_words=None):
    return [r for s in sp for _, rows in tables(s[2]) for r in rows if not is_none_row(r, none_words)]


def id_matches(x, y):
    return bool(x and y and (re.match(re.escape(x) + r"(?!\w)", y) or re.match(re.escape(y) + r"(?!\w)", x)))


def run_checks(checks, dsec, cfg=None, older=None, warns=None, none_words=None):
    """Errors from the template's declared checks, run on the document's sections (cfg: the project config, for `register`).
    A check naming a section the document lacks is a warning in `warns`, ending in the text `older`, when `older` is set."""
    errors = []
    for n, c in enumerate(checks or [], 1):
        tag = f"template check {n}"
        if isinstance(c, dict):
            if "kind" in c and not isinstance(c["kind"], str):
                errors.append(f"{tag}: kind must be text")
                continue
            bad_key = next((k for k in ("section", "rows_in", "headings_in", "listed_in", "sections_in", "register") if k in c and not isinstance(c[k], str)), None)
            if bad_key:
                errors.append(f"{tag}: {bad_key} must be text")
                continue
            if "columns" in c:
                cols = c["columns"]
                if not isinstance(cols, list) or not all(isinstance(x, str) for x in cols):
                    errors.append(f"{tag}: columns must be a list of text")
                    continue
            if "level" in c:
                lv = c["level"]
                if isinstance(lv, str) and re.fullmatch(r"[0-9]+", lv):
                    c = dict(c)
                    c["level"] = int(lv)
                elif isinstance(lv, bool) or not isinstance(lv, int):
                    errors.append(f"{tag}: level must be a whole number")
                    continue
            kind = c.get("kind")
        else:
            kind = None
        need = {"required_cells": ("section", "columns"), "equal_count": ("rows_in", "headings_in", "level"),
                "listed_have_sections": ("listed_in", "sections_in", "level"), "listed_have_rows": ("listed_in", "register", "rows_in"),
                "raci": ("section",)}.get(kind)
        if not need or any(k not in c for k in need):
            errors.append(f"{tag}: unknown kind or missing keys (kind {kind!r}, needs {need})")
            continue
        names = [c[k] for k in need if k in ("section", "rows_in", "headings_in", "listed_in", "sections_in")]
        spans = {nm: span(dsec, nm) for nm in names}
        gone = [nm for nm, sp in spans.items() if sp is None]
        if gone:
            if older and warns is not None:
                warns.append(f"{tag} ({kind}): section `{gone[0]}` not found: {older}")
            else:
                errors.append(f"{tag} ({kind}): section `{gone[0]}` not found (renamed or removed?)")
            continue
        if kind == "required_cells":
            tabs = [t for s in spans[c["section"]] for t in tables(s[2])]
            if not tabs:
                errors.append(f"`{c['section']}`: no table found")
            for head, rows in tabs:
                h = [norm(x) for x in head]
                for col in c["columns"]:
                    if norm(col) not in h:
                        errors.append(f"`{c['section']}`: column `{col}` missing")
                        continue
                    i = h.index(norm(col))
                    for r in rows:
                        if not is_none_row(r, none_words) and (i >= len(r) or not r[i]):
                            errors.append(f"`{c['section']}` row `{pc.inline(r[0] or '?')}`: {col} empty (write \"not set\" + open question, or \"none\" when there is nothing to list)")
        elif kind == "equal_count":
            rows = len(data_rows(spans[c["rows_in"]], none_words))
            heads = sum(1 for lv, _, _ in spans[c["headings_in"]] if lv == c["level"])
            if rows != heads:
                errors.append(f"`{c['rows_in']}` has {rows} rows but `{c['headings_in']}` has {heads} level-{c['level']} headings (must be equal)")
        elif kind == "listed_have_rows":
            prefix = ((((cfg or {}).get("registers") or {}).get(c["register"]) or {}).get("prefix"))
            if not isinstance(prefix, str) or not prefix:
                errors.append(f"{tag} ({kind}): register `{c['register']}` has no prefix in the config")
                continue
            have = {r[0].strip("`") for r in data_rows(spans[c["rows_in"]], none_words) if r}
            named = re.compile(rf"\(({re.escape(prefix)}-[0-9]+)\)\s*$")  # the trailing (ID); a title may mention another id
            for s in spans[c["listed_in"]]:
                for line in s[2].splitlines():
                    m = re.match(r"\s*[-*+]\s+`?([^\s`]+)", line)
                    if m and named.search(line) and m.group(1) not in have:
                        errors.append(f"`{c['rows_in']}` has no row for `{pc.inline(m.group(1))}` (listed in `{c['listed_in']}`)")
        elif kind == "raci":
            tabs = [t for s in spans[c["section"]] for t in tables(s[2])]
            if not tabs:
                errors.append(f"`{c['section']}`: no table found")
            for head, rows in tabs:
                if len(head) < 2:
                    errors.append(f"`{c['section']}`: table must have at least one role column")
                    continue
                for r in rows:
                    if is_none_row(r, none_words):
                        continue
                    label = pc.inline((r[0] if r and r[0] else "?").strip("`"))
                    a_count = 0
                    r_count = 0
                    bad_cells = []
                    for cell_val in r[1:]:
                        raw = cell_val.strip("`*_ \t")
                        if not raw or raw in ("-", "\u2014", "\u2013"):
                            continue
                        tokens = [tok for tok in re.split(r"[\s/,+]+", raw.upper()) if tok]
                        if not tokens or any(tok not in ("R", "A", "C", "I") for tok in tokens):
                            bad_cells.append(cell_val)
                            continue
                        a_count += tokens.count("A")
                        r_count += tokens.count("R")
                    if bad_cells:
                        errors.append(f"`{c['section']}` row `{label}`: invalid RACI cell {pc.inline(', '.join(repr(x) for x in bad_cells))} (use R, A, C, I or blank)")
                    if a_count != 1:
                        errors.append(f"`{c['section']}` row `{label}`: must have exactly one A (found {a_count})")
                    if r_count < 1:
                        errors.append(f"`{c['section']}` row `{label}`: must have at least one R (found 0)")
        else:
            heads = [norm(t) for lv, t, _ in spans[c["sections_in"]] if lv == c["level"]]
            for r in data_rows(spans[c["listed_in"]], none_words):
                x = norm(r[0]) if r and r[0] else ""
                if x and not any(id_matches(x, y) for y in heads):
                    errors.append(f"`{c['sections_in']}` has no level-{c['level']} heading for `{pc.inline(r[0])}` (listed in `{c['listed_in']}`)")
    return errors


DASHES = "\u2013\u2014\u2212"


def lookalike_dashes(text, cfg):
    """(line, id) for each id written with an en dash, em dash or minus sign; fenced code is skipped, lines are kept."""
    text = FENCE.sub(lambda m: "\n" * m.group().count("\n"), text)
    prefixes = "|".join([re.escape(p) for p in pc.register_prefixes(cfg)] + ["[A-Z]{1,4}"])
    rx = re.compile(rf"(?<![A-Za-z0-9])(?:{prefixes})[{DASHES}][0-9]+[A-Za-z]?")
    return [(n, m.group()) for n, line in enumerate(text.splitlines(), 1) for m in rx.finditer(line)]


def duplicate_ids(text, cfg=None):
    id_rx = re.compile(r"[A-Z]{1,4}-[0-9]+[A-Za-z]?")
    cfg_rx = None
    if cfg:
        prefixes = pc.register_prefixes(cfg)
        cfg_rx = re.compile(r"(?:" + "|".join(re.escape(p) for p in prefixes) + r")-[0-9]+[A-Za-z]?")
    dups = set()
    for _, rows in tables(strip_fences(text)):
        seen = set()
        for r in rows:
            cell = r[0].strip("`") if r else ""  # ids may be written as `DEC-001`
            if id_rx.fullmatch(cell) or (cfg_rx and cfg_rx.fullmatch(cell)):
                (dups if cell in seen else seen).add(cell)
    return sorted(dups)


def check_head(tfm, fm, errors, warns):
    """Front-matter keys the template has, and its template_version."""
    errors += [f"front matter key `{k}` missing" for k in tfm if k not in ("checks", "based_on") and k not in fm]
    tv, dv = tfm.get("template_version"), fm.get("template_version")
    if tv is not None and dv != tv:
        warns.append(f"template_version {pc.inline(dv)} differs from template v{tv}" if dv is not None else f"no template_version (template is v{tv})")


def check_tail(text, body, errors, warns, draft, cfg=None):
    """Placeholders, HTML comments (a warning in a draft) and duplicate ids left in a document."""
    # comments in a draft may quote placeholders (templates explain them there), so only visible text counts
    if re.search(r"\{\{.*?\}\}", re.sub(r"<!--.*?-->", "", strip_fences(text), flags=re.S)):
        errors.append("unreplaced {{placeholder}} left in text")
    if "<!--" in strip_fences(body):
        if draft:
            warns.append("template comments are kept in a draft; Finish removes them")
        else:
            errors.append("HTML comment `<!--` left in document (remove template/author notes)")
    if dups := duplicate_ids(body, cfg):
        errors.append("duplicate IDs in one table: " + ", ".join(dups[:8]))


def check_translation_light(tfm, fm, text, body, cfg=None):
    """(errors, warnings) for a translation document (light check)."""
    errors, warns = [], []
    check_head(tfm or {}, fm, errors, warns)
    dsec = sections(body)
    if sum(1 for lv, _, _ in dsec if lv == 1) != 1:
        errors.append("document must have exactly one `#` title")
    check_tail(text, body, errors, warns, fm.get("status") == "draft", cfg)
    return errors, warns


def check(root, cfg, text, hints=None):
    """(errors, warnings) for one document's text. A list passed as hints gets one line per missing template heading."""
    errors, warns = [], []
    try:
        fm, body = pc.split_front_matter(text, strict=True)
    except pc.yaml.YAMLError as ex:
        return [f"front matter is not valid YAML ({pc.inline(str(ex).splitlines()[0])}); quote values with {{{{ }}}} or ':'"], warns
    if fm is None:
        return errors, ["no front matter (no type, so no template to check against)"]
    tid = fm.get("type")
    dt = cfg["doc_types"].get(tid) if isinstance(tid, str) else None
    if not dt:
        return [f"front matter type `{pc.inline(tid)}` is not a doc type in the config"], warns
    try:
        tpl, tpl_source = pc.find_asset(root, cfg, "templates", dt.get("template", f"{tid}.md"))
    except ValueError as e:
        return [str(e)], warns
    tpl_name = dt.get("template", f"{tid}.md")
    if not tpl.exists():
        return [f"template {tpl_name} not found"], warns
    draft_lang = pc.languages(cfg)["draft"]
    none_words = None
    try:
        if tpl_source == "skill" and not pc.is_english(draft_lang):
            i18n = pc.load_i18n(root, cfg, draft_lang, strict=False)
            if i18n.has_file:
                tpl_text = pc.localize_template(cfg, tid, draft_lang, root=root, i18n=i18n)
                none_words = {i18n.t("None"), i18n.t("none")}
            else:
                tpl_text = pc.read(tpl)
        else:
            tpl_text = pc.read(tpl)
            if not pc.is_english(draft_lang):
                i18n = pc.load_i18n(root, cfg, draft_lang, strict=False)
                if i18n.has_file:
                    none_words = {i18n.t("None"), i18n.t("none")}
        tfm, tbody = pc.split_front_matter(tpl_text, strict=True)
    except UnicodeDecodeError:
        return [f"template {tpl_name}: not UTF-8 text"], warns
    except pc.yaml.YAMLError:
        return [f"template {tpl_name}: template front matter invalid"], warns
    tfm = tfm or {}
    if fm.get("translation_of") is not None:
        return check_translation_light(tfm, fm, text, body, cfg)
    check_head(tfm, fm, errors, warns)

    tsec, dsec = sections(tbody), sections(body)
    tv, dv = tfm.get("template_version"), fm.get("template_version")
    is_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
    older = f"the document is template v{dv}, the template is v{tv}; update the document to the newest template (redraft it, or add the section)" if is_num(tv) and is_num(dv) and dv < tv else None
    md = dt.get("max_heading_depth")
    if isinstance(md, int) and not isinstance(md, bool):
        for lv, title, _ in dsec:
            if lv > md:
                warns.append(f"heading `{'#' * lv} {pc.inline(title)}` is deeper than doc_types.{tid}.max_heading_depth ({md})")
    if sum(1 for lv, _, _ in dsec if lv == 1) != 1:
        errors.append("document must have exactly one `#` title")
    pos = -1
    matched, missing = {}, []  # template section index -> document section index; template indexes found nowhere
    for k, (lv, title, ttext) in enumerate(tsec):
        if lv == 1 or is_slot(title):
            continue
        rx = heading_rx(title)
        hit = lambda i, d: d[0] == lv and rx.match(norm(d[1]))
        idx = next((i for i, d in enumerate(dsec) if i > pos and hit(i, d)), None)
        if idx is None:
            moved = any(hit(i, d) for i, d in enumerate(dsec))
            if moved:
                errors.append(f"heading `{'#' * lv} {title}` is out of order")
            else:
                if older:
                    warns.append(f"missing {'#' * lv} {title}: {older}")
                else:
                    errors.append(f"heading `{'#' * lv} {title}` is missing")
                missing.append(k)
            continue
        pos = matched[k] = idx
        tt, dt_ = tables(ttext), tables(dsec[idx][2])
        if tt:
            if not dt_:
                errors.append(f"`{title}`: table with columns {tt[0][0]} is missing")
            else:
                th = [norm(c) for c in tt[0][0]]
                dh = [norm(c) for c in dt_[0][0]]
                if th and is_slot(tt[0][0][-1]):
                    fixed = th[:-1]
                    if dh[:len(fixed)] != fixed or len(dh) < len(th):
                        msg = f"`{title}`: table columns {pc.inline(dt_[0][0])} should start with {tt[0][0][:-1]} followed by one or more columns"
                        (warns if older else errors).append(f"{msg}: {older}" if older else msg)
                elif dh != th:
                    msg = f"`{title}`: table columns {pc.inline(dt_[0][0])} should be {tt[0][0]}"
                    (warns if older else errors).append(f"{msg}: {older}" if older else msg)
    rxs = [(lv, heading_rx(t)) for lv, t, _ in tsec]
    unexpected = [i for i, (lv, t, _) in enumerate(dsec) if not any(l == lv and r.match(norm(t)) for l, r in rxs)]
    extra = [dsec[i][1] for i in unexpected if dsec[i][0] == 2]
    for k in (missing if hints is not None else ()):
        lv, title = tsec[k][0], tsec[k][1]
        lo = max((d for j, d in matched.items() if j < k), default=-1)
        hi = min((d for j, d in matched.items() if j > k), default=len(dsec))
        same = next((i for i in unexpected if lo < i < hi and dsec[i][0] == lv), None)
        hints.append(f"add `{'#' * lv} {title}`" + (f" (or rename `{'#' * lv} {pc.inline(dsec[same][1])}`)" if same is not None else ""))
        if same is not None:
            unexpected.remove(same)
    if extra:
        warns.append("extra sections: " + "; ".join(pc.inline(x) for x in extra[:6]) + (" ..." if len(extra) > 6 else ""))
    warns += [f"`{t}`: empty table (keep the header and add one row: None)" for lv, t, txt in dsec if lv == 2 for _, rows in tables(txt) if not rows]

    check_tail(text, body, errors, warns, fm.get("status") == "draft", cfg)
    return errors + run_checks(tfm.get("checks"), dsec, cfg, older, warns, none_words=none_words), warns


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--suggest", action="store_true", help="also print a hint per missing template heading (writes nothing)")
    ap.add_argument("files", nargs="*", help="documents to check (default: every .md under paths.documents)")
    ap.add_argument("--dashes", action="store_true", help="report look-alike dashes in ids instead of the structure checks")
    a = ap.parse_args(argv)
    root = Path(a.project).resolve()
    if not root.is_dir():
        ap.error(f"project folder not found: {a.project}")
    cfg = pc.load_config(root)
    files = [Path(f) for f in a.files] or pc.md_files(root, root / cfg["paths"]["documents"])
    bad = 0
    if a.dashes:
        for f in files:
            if not f.is_file():
                print(f"ERROR {f}: not a file")
                bad += 1
                continue
            try:
                hits = lookalike_dashes(pc.read(f), cfg)
            except UnicodeDecodeError:
                print(f"ERROR {f}: not UTF-8 text")
                bad += 1
                continue
            rel = f.resolve().relative_to(root) if root in f.resolve().parents else f
            if hits:
                print("\n".join(f"{rel}:{n}: look-alike dash in {i}, use -" for n, i in hits))
            bad += len(hits)
        print(f"\n{bad} finding(s)")
        return 1 if bad else 0
    for f in files:
        if not f.is_file():
            print(f"ERROR {f}: not a file")
            bad += 1
            continue
        hints = [] if a.suggest else None
        try:
            errors, warns = check(root, cfg, pc.read(f), hints)
        except UnicodeDecodeError:
            errors, warns = ["not UTF-8 text"], []
        rel = f.resolve().relative_to(root) if root in f.resolve().parents else f
        print("\n".join([f"ERROR {rel}: {e}" for e in errors] + [f"warn  {rel}: {w}" for w in warns] + [f"hint  {rel}: {h}" for h in hints or ()]) or f"ok    {rel}")
        bad += bool(errors)
    for rel_str, unused in pc.unused_project_strings(root, cfg):
        print(f"warn  {rel_str}: unused key(s) in strings file: {', '.join(unused[:10])}" + (f" (+{len(unused) - 10} more)" if len(unused) > 10 else ""))
    print(f"\n{bad} file(s) with structure errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
