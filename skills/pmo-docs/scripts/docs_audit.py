#!/usr/bin/env python3
"""Mechanical documentation audit. Prints a Markdown report, exits 1 when there are findings
(2 for a usage error, including a project folder that does not exist).

Usage:
    python3 docs_audit.py [--project ROOT] [--as-of YYYY-MM-DD] [--closing]

Walks the documents folder (paths.documents). A document's type is its front-matter `type` and must
be a doc type in the config. Checks:
  front matter  `type` is present and is a known doc type
  glossary      glossary files (rows, ids, sections) and the names file are well formed
  stale         a document with `status: finished` is stale when the hash recorded in its front matter for any
                register in the type's `generated_from` or setting in `quoted_settings` differs from the current
                hash (a draft whose recorded hash differs is also listed here as behind)
  translation behind a finished translation whose source_hash differs from body_hash of its original
  parity        a translation differing in headings, tables, ids, numbers, list items and ticked boxes from its original
  old           a finished document is older than its type's `stale_days` (front-matter
                `last_updated`; a finished document without it is a front-matter finding)
  broken links  relative Markdown links that point at a missing file
  registers_xref an open register entry whose `registers.<name>.refs` field points at an id that is dropped, closed
                or superseded (ids only are printed)

Recorded hashes (written by the Finish step) live in front matter as
    source_hashes: {tasks: "ab12cd34", risks: "0f9e8d7c", vocab.risk_level: "1a2b3c4d"}
Each register value is the first 8 hex characters of the SHA-256 of the register file's bytes, with CRLF
line endings read as LF (see register_hash); a register file that does not exist hashes to "none".
Each quoted_settings value is the first 8 hex characters of the SHA-256 of the setting's effective value
as JSON with sorted keys (see setting_hash). Quote the values: an
all-digit hash such as 12345678 would be read as a number and is reported as "quote the hash".
Docs-vs-code drift is not mechanical: the docs-audit playbook covers it.

--closing prints the closing readiness report instead (read-only, nothing is changed): counts first, then one line
per item that blocks setting `project.stage: closed`: open tasks, actions, changes and decisions; goals not accepted;
open risks and issues with no `handed_to`; drafts not yet finished; stale or
old documents. Exit 1 when anything blocks closing.

Exit codes: 0 clean, 1 findings, 2 usage or a config the skill refuses.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import parity_check as pcheck  # noqa: E402
import pmo_common as pc  # noqa: E402
import structure_check as scheck  # noqa: E402


def _unquote(s):
    """Decode %XX escapes in a link target (UTF-8)."""
    return re.sub(r"(?:%[0-9A-Fa-f]{2})+", lambda m: bytes.fromhex(m[0].replace("%", "")).decode("utf-8", "replace"), s)


CHECKS = (
    "front matter", "structure", "stale", "old", "broken links", "override drift",
    "missing translations", "translation behind", "parity", "glossary", "names",
    "registers_xref", "registry integrity", "strings",
)
STALE_CHECKS = ("stale", "translation behind")


def register_hash(root, cfg, name):
    """8 hex characters of the SHA-256 of a register's file (with CRLF line endings read as LF), or "none" when the file is missing."""
    f = Path(root) / cfg["paths"]["registers"] / cfg["registers"][name]["file"]
    return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8] if f.exists() else "none"


def setting_hash(cfg, path):
    """8 hex characters of the SHA-256 of a dotted config path's effective value as JSON with sorted keys."""
    node = cfg
    for part in path.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    return hashlib.sha256(json.dumps(node, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:8]


def source_hashes(root, cfg, info):
    """Ordered map of source key -> 8-hex hash for a doc type: its generated_from registers, then its quoted_settings."""
    out = {r: register_hash(root, cfg, r) for r in info.get("generated_from") or [] if r in cfg.get("registers", {})}
    for path in info.get("quoted_settings") or []:
        out[path] = setting_hash(cfg, path)
    return out


def audit_translation(root, cfg, path, base, fm, text) -> list[tuple[str, str]]:
    """Findings for one translation. All 'front matter' unless named."""
    rel = path.relative_to(base)
    out = []

    trans_of = fm.get("translation_of")
    if not isinstance(trans_of, str) or not trans_of.strip():
        return [("front matter", f"`{rel}` - translation_of does not name a document")]

    p_trans = Path(trans_of)
    if p_trans.is_absolute() or ".." in p_trans.parts or pc.outside(base, trans_of):
        return [("front matter", f"`{rel}` - translation_of does not name a document")]

    orig_path = (base / trans_of).resolve()
    if not orig_path.is_file():
        return [("front matter", f"`{rel}` - translation_of does not name a document")]

    try:
        orig_text = pc.read(orig_path)
    except UnicodeDecodeError:
        return [("front matter", f"`{rel}` - the original is not UTF-8 text")]
    orig_fm, _ = pc.split_front_matter(orig_text)
    orig_fm = orig_fm or {}

    if "translation_of" in orig_fm:
        return [("front matter", f"`{rel}` - the original is itself a translation")]

    trans_langs = pc.languages(cfg).get("translations", [])
    lang = fm.get("lang")
    if not lang or not isinstance(lang, str) or lang not in trans_langs:
        out.append(("front matter", f"`{rel}` - lang {lang} is not a translation language in the config"))

    ty = fm.get("type")
    if isinstance(ty, str) and isinstance(lang, str) and lang in trans_langs:
        if lang not in pc.type_translations(cfg, ty):
            out.append(("front matter", f"`{rel}` - type {ty} is not translated into {lang}"))

    if isinstance(lang, str) and not path.name.endswith(f".{lang}.md"):
        out.append(("front matter", f"`{rel}` - the file name should end in .{lang}.md"))

    if isinstance(lang, str) and lang in trans_langs:
        expected_dir = pc.languages(cfg)["info"].get(lang, {}).get("dir")
        if fm.get("dir") != expected_dir:
            out.append(("front matter", f"`{rel}` - dir should be {expected_dir}"))

    if fm.get("type") != orig_fm.get("type"):
        out.append(("front matter", f"`{rel}` - type differs from the original"))

    if "source_hashes" in fm:
        out.append(("front matter", f"`{rel}` - translations record source_hash, not source_hashes"))

    sh = fm.get("source_hash")
    if sh is None or not isinstance(sh, str):
        out.append(("front matter", f"`{rel}` - source_hash is missing or not quoted text"))

    is_finished = fm.get("status") == "finished"
    orig_finished = orig_fm.get("status") == "finished"
    if is_finished and not orig_finished:
        out.append(("front matter", f"`{rel}` - finished, but its original is not finished"))

    if is_finished and isinstance(sh, str):
        if pc.body_hash(orig_text) != sh:
            out.append(("translation behind", f"`{rel}` - translation behind its original: the original changed since it was translated"))

    if isinstance(lang, str) and lang in pc.languages(cfg)["info"]:
        parity_messages = pcheck.compare(orig_text, text, pc.languages(cfg)["info"][lang], cfg)
        for msg in parity_messages:
            out.append(("parity", f"`{rel}` - {msg}"))

    return out


_NAME_TOKENS = {
    "{period}": r"(?:\d{4}-\d{2}|\d{4}-W\d{2}|\d{4}-\d{2}-\d{2}(?:\.\.\d{4}-\d{2}-\d{2})?)",
    "{date}": r"\d{4}-\d{2}-\d{2}",
    "{subproject}": r"[^/\\]+",
    "{title}": r".+",
}


def _name_matches_pattern(filename: str, pattern: str) -> bool:
    """True when `filename` matches a doc_types.<type>.name pattern (e.g. '{period} - {title}.md')."""
    if not isinstance(pattern, str) or not pattern:
        return True
    parts = re.split(r"(\{period\}|\{date\}|\{subproject\}|\{title\})", pattern)
    rx = "".join(_NAME_TOKENS.get(p, re.escape(p)) for p in parts)
    return re.fullmatch(rx, filename) is not None


def audit_file(root, cfg, path, base, today):
    """[(check, message)] for one document."""
    rel = path.relative_to(base)
    out = []
    try:
        text = pc.read(path)
    except UnicodeDecodeError:
        return [("front matter", f"`{rel}` - not UTF-8 text")]
    try:
        fm, _ = pc.split_front_matter(text, strict=True)
    except pc.yaml.YAMLError as e:
        lines = str(e).splitlines()
        first_line = lines[0] if lines else str(e)
        return [("front matter", f"`{rel}` - front matter is not valid YAML ({first_line})")]
    if fm is None:
        return [("front matter", f"`{rel}` - no front matter")]
    ty = fm.get("type")
    if not ty:
        out.append(("front matter", f"`{rel}` - front matter has no `type`"))
    t = cfg["doc_types"].get(ty) if isinstance(ty, str) else None
    if ty and not t:
        out.append(("front matter", f"`{rel}` - type `{fm['type']}` is not a doc type in the config"))
    if "status" in fm and fm["status"] not in ("draft", "finished"):
        bad_status = fm["status"]
        out.append(("front matter", f"`{rel}` - status `{bad_status}` is not draft or finished"))
    if "translation_of" in fm:
        out.extend(audit_translation(root, cfg, path, base, fm, text))
    else:
        if t and isinstance(t.get("name"), str) and not _name_matches_pattern(path.name, t["name"]):
            out.append(("front matter", f"`{rel}` - file name does not match `{ty}` name pattern `{t['name']}`"))
        if "lang" in fm:
            langs = pc.languages(cfg)
            draft_lang = langs["draft"]
            lang = fm.get("lang")
            if not isinstance(lang, str) or lang != draft_lang:
                out.append(("front matter", f"`{rel}` - lang {lang} does not match the draft language ({draft_lang})"))
            else:
                expected_dir = langs["info"].get(draft_lang, {}).get("dir") or "ltr"
                if fm.get("dir") != expected_dir:
                    out.append(("front matter", f"`{rel}` - dir should be {expected_dir}"))
        if t and fm.get("status") == "finished":
            recorded = fm.get("source_hashes") or {}
            if not isinstance(recorded, dict):
                out.append(("front matter", f"`{rel}` - source_hashes must be a map of register to hash"))
                recorded = {}
            for reg in t.get("generated_from") or []:
                if reg not in cfg["registers"]:
                    continue
                if reg not in recorded:
                    out.append(("stale", f"`{rel}` - no recorded hash for register `{reg}`"))
                elif not isinstance(recorded[reg], str):
                    out.append(("front matter", f"`{rel}` - recorded hash for register `{reg}` is not text: quote the hash"))
                elif recorded[reg] != register_hash(root, cfg, reg):
                    out.append(("stale", f"`{rel}` - register `{reg}` changed since the document was finished"))
            for setting in t.get("quoted_settings") or []:
                if setting not in recorded:
                    out.append(("stale", f"`{rel}` - no recorded hash for setting `{setting}`"))
                elif not isinstance(recorded[setting], str):
                    out.append(("front matter", f"`{rel}` - recorded hash for setting `{setting}` is not text: quote the hash"))
                elif recorded[setting] != setting_hash(cfg, setting):
                    out.append(("stale", f"`{rel}` - setting `{setting}` changed since the document was finished"))
            try:
                stamp = pc.to_date(fm.get("last_updated"))
            except ValueError:
                stamp = None
                out.append(("front matter", f"`{rel}` - last_updated is not a YYYY-MM-DD date"))
            else:
                if stamp is None:
                    out.append(("front matter", f"`{rel}` - finished but has no `last_updated`"))
            if stamp and t.get("stale_days") and (today - stamp).days > t["stale_days"]:
                out.append(("old", f"`{rel}` - {(today - stamp).days} days old (limit {t['stale_days']})"))
            if pc.translate_flag(cfg, ty) != "after-close":
                for lang in pc.type_translations(cfg, ty):
                    trans_rel = pc.translation_rel(rel.as_posix(), lang)
                    if not (base / trans_rel).is_file():
                        out.append(("missing translations", f"`{rel}` - missing `{lang}` translation (`{trans_rel}`)"))
        elif t and fm.get("status") == "draft":
            recorded = fm.get("source_hashes")
            if isinstance(recorded, dict):
                for reg in t.get("generated_from") or []:
                    if reg not in cfg["registers"]:
                        continue
                    if reg in recorded and recorded[reg] != register_hash(root, cfg, reg):
                        out.append(("stale", f"`{rel}` - draft is behind: register `{reg}` changed since the draft was made"))
                for setting in t.get("quoted_settings") or []:
                    if setting in recorded and recorded[setting] != setting_hash(cfg, setting):
                        out.append(("stale", f"`{rel}` - draft is behind: setting `{setting}` changed since the draft was made"))
    if t:
        s_errors, _ = scheck.check(root, cfg, text)
        for err in s_errors:
            out.append(("structure", f"`{rel}` - {err}"))
    unfenced = re.sub(r"^ {0,3}(```|~~~).*?^ {0,3}\1[^\n]*$", "", text, flags=re.S | re.M)  # links in fenced code are examples
    cleaned = re.sub(r"(`+)[^\n]+?\1", "", unfenced)
    for m in re.finditer(r"""\]\(\s*(?:<([^>\n]*)>|([^)\s]+))(?:\s+(?:"[^"\n]*"|'[^'\n]*'))?\s*\)""", cleaned):
        target = m.group(1) if m.group(1) is not None else m.group(2)
        if not target or target.startswith(("#", "/")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
            continue
        if not (path.parent / _unquote(target.split("#")[0])).exists():
            out.append(("broken links", f"`{rel}` -> `{target}`"))
    return out


def _drift(rel_str: str, own_fm: dict | None, default_fm: dict | None, version_key: str, expected_name: str, kind: str) -> str | None:
    own_fm = own_fm or {}
    default_fm = default_fm or {}
    default_ver = default_fm.get(version_key)
    if not isinstance(default_ver, int):
        default_ver = 1

    raw_based_on = own_fm.get("based_on")
    if raw_based_on is None or raw_based_on == "":
        return f"`{rel_str}` - no based_on; add based_on: {expected_name}@{default_ver} after comparing with the default"

    val_str = str(raw_based_on).strip()
    m = re.match(r"^([^@]+)@(\d+)$", val_str)
    if not m:
        return f"`{rel_str}` - based_on {val_str} is not in the form TYPE@NUMBER"

    name, ver_str = m.group(1).strip(), m.group(2)
    if name != expected_name:
        return f"`{rel_str}` - based_on names {name}, the default is {expected_name}"

    own_ver = int(ver_str)
    if own_ver < default_ver:
        return f"`{rel_str}` - the default {kind} moved from v{own_ver} to v{default_ver}; update the override to the newest {kind} version (compare them, then raise based_on)"
    if own_ver > default_ver:
        return f"`{rel_str}` - based_on v{own_ver} is newer than the default (v{default_ver})"

    return None


def _template_msg(rel_str, own_file, default_file):
    own_fm = pc.split_front_matter(pc.read(own_file))[0]
    def_fm = pc.split_front_matter(pc.read(default_file))[0]
    expected_type = (def_fm or {}).get("type") or own_file.stem
    return _drift(rel_str, own_fm, def_fm, "template_version", expected_type, "template")


def template_drift(root, cfg) -> list[str]:
    """One message per project template in paths.templates whose default (same file name in the skill's
    assets/templates) exists and whose based_on is missing, malformed, names another type, or has a version
    below the default's template_version. A project template with no default is skipped."""
    base = Path(root) / cfg["paths"]["templates"]
    if not base.exists():
        return []
    out = []
    for p in pc.md_files(root, base):
        rel = p.relative_to(base)
        default_file = pc.SKILL / "assets" / "templates" / rel.name
        if not default_file.exists():
            continue
        try:
            msg = _template_msg(str(rel), p, default_file)
        except UnicodeDecodeError:
            msg = f"`{rel}` - not UTF-8 text"
        if msg:
            out.append(msg)
    return out


def playbook_drift(root, cfg) -> list[str]:
    """One message per project playbook in paths.playbooks whose default exists in references and has drift."""
    playbooks_path = cfg["paths"].get("playbooks")
    if not playbooks_path:
        return []
    base = Path(root) / playbooks_path
    if not base.exists():
        return []
    out = []
    for p in pc.md_files(root, base):
        rel = p.relative_to(base)
        default_file = pc.SKILL / "references" / rel
        if not default_file.exists():
            continue
        try:
            own_fm = pc.split_front_matter(pc.read(p))[0]
            def_fm = pc.split_front_matter(pc.read(default_file))[0]
        except UnicodeDecodeError:
            out.append(f"`{rel.as_posix()}` - not UTF-8 text")
            continue
        expected_name = rel.with_suffix("").as_posix()
        msg = _drift(rel.as_posix(), own_fm, def_fm, "playbook_version", expected_name, "playbook")
        if msg:
            out.append(msg)
    return out


def drift_state(root, cfg, tpl_path: Path, tpl_source: str) -> str:
    """Return 'yes' | 'no' | 'n/a' for a template's drift status."""
    if tpl_source != "project":
        return "n/a"
    default_file = pc.SKILL / "assets" / "templates" / tpl_path.name
    if not default_file.exists():
        return "n/a"
    return "yes" if _template_msg(tpl_path.name, tpl_path, default_file) else "no"


def glossary_problems(root, cfg) -> list[str]:
    """Each language's glossary file: the `## Approved` and `## Proposed` sections exist, and every row has a `G-nnn` ID that no other row uses.
    An optional `## Do not translate` section (a bullet list of terms) is allowed. Any other `##` heading is reported: the section names must match exactly."""
    out = []
    for lang in (cfg.get("languages") or {}):
        g = pc.glossary_path(cfg, lang)
        f = Path(root) / g if g else None
        if not f or not f.is_file():
            continue
        try:
            lines = pc.read(f).splitlines()
        except (UnicodeDecodeError, OSError):
            out.append(f"{g}: not readable as UTF-8 text")
            continue
        for sec in ("Approved", "Proposed"):
            if f"## {sec}" not in (ln.strip() for ln in lines):
                out.append(f"{g}: missing the `## {sec}` section")
        for n, line in enumerate(lines, 1):
            if re.match(r"##\s", line) and line.strip() not in ("## Approved", "## Proposed", "## Do not translate"):
                out.append(f"{g}:{n}: heading `{line.strip()}` must match exactly `## Approved`, `## Proposed` or `## Do not translate`")
        seen = {}
        for n, line in enumerate(lines, 1):
            if not line.startswith("|"):
                continue
            cell = line.strip("| ").split("|")[0].strip()
            if cell == "ID" or set(cell) <= set("-: "):
                continue
            if not re.fullmatch(r"G-[0-9]{3,}", cell):
                out.append(f"{g}:{n}: first column `{cell}` is not an ID like G-001")
            elif cell in seen:
                out.append(f"{g}:{n}: ID {cell} is also used on line {seen[cell]}")
            else:
                seen[cell] = n
    return out


def names_problems(root, cfg) -> list[str]:
    """Each language's names file: `approved` and `proposed` maps of register -> id (the roster's slug) -> field -> text. The register, id and field must exist, and an id is not in both maps."""
    out = []
    for lang in (cfg.get("languages") or {}):
        n = pc.names_path(cfg, lang)
        f = Path(root) / n if n else None
        if not f or not f.is_file():
            continue
        try:
            text = pc.read(f)
        except (UnicodeDecodeError, OSError):
            out.append(f"{n}: not readable as UTF-8 text")
            continue
        try:
            data = pc.load_yaml(text) or {}
        except Exception as e:  # noqa: BLE001 - any YAML error is a finding
            out.append(f"{n}: not valid YAML ({str(e).splitlines()[0]})")
            continue
        if not isinstance(data, dict) or set(data) - {"approved", "proposed"}:
            out.append(f"{n}: top level must be only `approved` and `proposed`")
            continue
        seen = set()
        for sec in ("approved", "proposed"):
            body = data.get(sec) or {}
            if not isinstance(body, dict):
                out.append(f"{n}: `{sec}` must be a map of register names")
                continue
            for reg, ids in body.items():
                rcfg = cfg["registers"].get(reg)
                if not rcfg:
                    out.append(f"{n}: {sec}.{reg} is not a register")
                    continue
                key = "slug" if reg == "roster" else "id"
                try:
                    known = {str(e.get(key)) for e in pc.load_register(root, cfg, reg) if isinstance(e, dict)}
                except (pc.yaml.YAMLError, AttributeError, ValueError):
                    continue  # render_views.py reports an unreadable register
                if ids is None:
                    continue
                if not isinstance(ids, dict):
                    out.append(f"{n}: {sec}.{reg} must be a map of ids")
                    continue
                for eid, fields in ids.items():
                    if str(eid) not in known:
                        out.append(f"{n}: {sec}.{reg}.{eid} is not an id in {reg}")
                    if (reg, str(eid)) in seen:
                        out.append(f"{n}: {reg}.{eid} is in both approved and proposed")
                    seen.add((reg, str(eid)))
                    for fld in (fields if isinstance(fields, dict) else {}):
                        if fld not in rcfg["fields"]:
                            out.append(f"{n}: {sec}.{reg}.{eid}.{fld} is not a field of {reg}")
    return out


GONE = ("dropped", "closed", "superseded")


def _gone_statuses(cfg, target: str) -> set[str]:
    tcfg = cfg.get("registers", {}).get(target)
    if isinstance(tcfg, dict) and "gone" in tcfg and tcfg["gone"] is not None:
        return set(pc.statuses(cfg, target, "gone"))
    return set(GONE)


def xref_problems(root, cfg) -> list[str]:
    """An open entry whose `registers.<name>.refs` field points at an entry whose status is in the target's `gone` list (default: dropped, closed, superseded). Names ids only."""
    out = []
    seen = set()
    for name, rcfg in cfg["registers"].items():
        if not isinstance(rcfg, dict) or not rcfg.get("refs"):
            continue
        key = "slug" if name == "roster" else "id"
        try:
            entries = [e for e in pc.load_register(root, cfg, name) if isinstance(e, dict)]
            gone = {}
            for target in {t for v in rcfg["refs"].values() for t in (v if isinstance(v, list) else [v]) if isinstance(t, str)}:
                tkey = "slug" if target == "roster" else "id"
                gone_set = _gone_statuses(cfg, target)
                gone[target] = {str(e.get(tkey)): e.get("status") for e in pc.load_register(root, cfg, target)
                                if isinstance(e, dict) and e.get("status") in gone_set}
        except (pc.yaml.YAMLError, AttributeError, ValueError, TypeError):
            continue  # render_views.py reports an unreadable register
        for e in entries:
            if e.get("status") in pc.statuses(cfg, name, "closed"):
                continue
            for field, target in rcfg["refs"].items():
                value = e.get(field)
                for v in value if isinstance(value, list) else [value]:
                    for t in target if isinstance(target, list) else [target]:
                        if v is not None and t in gone and str(v) in gone[t]:
                            sig = (name, e.get(key), field, str(v))
                            if sig not in seen:
                                seen.add(sig)
                                out.append(f"{name} {e.get(key)}: `{field}` points at {v}, which is {gone[t][str(v)]}")
                            break
    return out


def registry_integrity(root, cfg) -> list[str]:
    """Check that configured doc_types templates and schedule playbooks exist, and flag orphan project templates."""
    out = []
    doc_types = cfg.get("doc_types") or {}
    referenced = set()
    for ty, info in sorted(doc_types.items()):
        tpl_name = info.get("template", f"{ty}.md") if isinstance(info, dict) else f"{ty}.md"
        referenced.add(tpl_name)
        if not (isinstance(info, dict) and info.get("family")):
            out.append(f"`doc_types.{ty}.family` - not set")
        for path in pc.unset_settings(cfg, (info.get("quoted_settings") or []) if isinstance(info, dict) else []):
            out.append(f"`doc_types.{ty}.quoted_settings` - `{path}` is not a setting in the config; check the spelling")
        try:
            tpl_path, _ = pc.find_asset(root, cfg, "templates", tpl_name)
        except ValueError as e:
            out.append(f"`doc_types.{ty}.template` - {e}")
            continue
        if not tpl_path.is_file():
            out.append(f"`doc_types.{ty}.template` -> `{tpl_name}` not found")

    tpl_dir = Path(root) / cfg["paths"]["templates"]
    if tpl_dir.exists():
        for p in sorted(tpl_dir.rglob("*.md")):
            if not p.is_file():
                continue
            rel = p.relative_to(tpl_dir).as_posix()
            if rel not in referenced and p.name not in referenced:
                out.append(f"`{rel}` - orphan template (not referenced by any doc type)")

    for idx, item in enumerate(cfg.get("schedule") or []):
        if not isinstance(item, dict):
            continue
        recipe = item.get("recipe")
        if not isinstance(recipe, str) or not recipe.strip():
            continue
        recipe = recipe.strip()
        try:
            pb_path, _ = pc.find_asset(root, cfg, "playbooks", f"{recipe}.md")
        except ValueError as e:
            out.append(f"`schedule[{idx}]` - {e}")
            continue
        if not pb_path.is_file():
            out.append(f"`schedule[{idx}]` -> recipe `{recipe}` has no playbook")
    return out


def waiting_translations(root, cfg, files, base) -> list[str]:
    """Informational list of finished originals awaiting an after-close translation (not counted as findings)."""
    out = []
    for p in files:
        try:
            fm, _ = pc.split_front_matter(pc.read(p), strict=True)
        except (UnicodeDecodeError, pc.yaml.YAMLError):
            continue
        if not fm or "translation_of" in fm or fm.get("status") != "finished":
            continue
        ty = fm.get("type")
        if not isinstance(ty, str) or ty not in (cfg.get("doc_types") or {}):
            continue
        if pc.translate_flag(cfg, ty) != "after-close":
            continue
        rel = p.relative_to(base).as_posix()
        for lang in pc.type_translations(cfg, ty):
            trans_rel = pc.translation_rel(rel, lang)
            if not (base / trans_rel).is_file():
                out.append(f"`{rel}` - `{lang}` translation waiting for period close (`{trans_rel}`)")
    return out


def audit(root, cfg, today):
    """(files scanned, {check: [message]})."""
    base = Path(root) / cfg["paths"]["documents"]
    files = pc.md_files(root, base) if base.exists() else []
    found = {c: [] for c in CHECKS}
    for p in files:
        for check, msg in audit_file(root, cfg, p, base, today):
            found[check].append(msg)
    t_drift = template_drift(root, cfg)
    p_drift = playbook_drift(root, cfg)
    found["override drift"].extend(t_drift + p_drift)
    found["glossary"].extend(glossary_problems(root, cfg))
    found["names"].extend(names_problems(root, cfg))
    found["registers_xref"].extend(xref_problems(root, cfg))
    found["registry integrity"].extend(registry_integrity(root, cfg))
    for rel_str, unused in pc.unused_project_strings(root, cfg):
        found["strings"].append(f"`{rel_str}`: unused key(s) in strings file: {', '.join(unused[:10])}" + (f" (+{len(unused) - 10} more)" if len(unused) > 10 else ""))
    if not found["strings"]:
        del found["strings"]
    return len(files), found


def closing_blockers(root, cfg, today):
    """[(group, [line])] for what blocks closing the project; ids and titles only, never other text."""
    out = []

    def entries(name):
        try:
            return [e for e in pc.load_register(root, cfg, name) if isinstance(e, dict)]
        except (pc.yaml.YAMLError, AttributeError, ValueError):
            return []  # render_views.py reports an unreadable register

    def line(e):
        return f"{e.get('id')} {e.get('title') or e.get('text') or ''}".strip()

    def open_ones(name):
        closed = pc.statuses(cfg, name, "closed")
        return [e for e in entries(name) if e.get("status") not in closed]

    for name in ("tasks", "actions", "changes", "decisions"):
        out.append((f"open {name}", [f"{line(e)} ({e.get('status')})" for e in open_ones(name)]))
    out.append(("goals not accepted", [line(e) for e in open_ones("goals") if not e.get("accepted_on")]))
    for name in ("risks", "issues"):
        out.append((f"open {name} not handed over", [line(e) for e in open_ones(name) if not e.get("handed_to")]))
    base = Path(root) / cfg["paths"]["documents"]
    drafts = []
    files = pc.md_files(root, base) if base.exists() else []
    for p in files:
        try:
            fm, _ = pc.split_front_matter(pc.read(p), strict=True)
        except (UnicodeDecodeError, pc.yaml.YAMLError):
            continue  # the docs audit reports it
        if fm and fm.get("status") == "draft" and "translation_of" not in fm:
            drafts.append(f"`{p.relative_to(base)}`")
    out.append(("drafts not finished", drafts))
    _, found = audit(root, cfg, today)
    out.append(("stale documents", found["stale"] + found["old"]))
    return out


def closing_report(root, cfg, today):
    """(report text, number of blockers)."""
    groups = closing_blockers(root, cfg, today)
    total = sum(len(items) for _, items in groups)
    lines = [f"# Closing readiness - {today}", "", "## Counts", ""]
    lines += [f"- {name}: {len(items)}" for name, items in groups]
    for name, items in groups:
        if items:
            lines += ["", f"## {name.capitalize()} ({len(items)})", ""] + [f"- {pc.inline(x)}" for x in items]
    lines += ["", f"**Blockers: {total}**" if total else "**Nothing blocks closing.**"]
    return "\n".join(lines), total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date used for age checks (default: today)")
    ap.add_argument("--closing", action="store_true",
                    help="report what blocks setting project.stage to closed, instead of the docs audit")
    args = ap.parse_args(argv)
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    cfg = pc.load_config(args.project)
    if args.closing:
        text, total = closing_report(args.project, cfg, args.as_of)
        print(text)
        return 1 if total else 0
    base = Path(args.project) / cfg["paths"]["documents"]
    files = pc.md_files(args.project, base) if base.exists() else []
    count, found = audit(args.project, cfg, args.as_of)
    waiting = waiting_translations(args.project, cfg, files, base)
    i18n = pc.load_i18n(args.project, cfg, strict=False)
    t, num = i18n.t, i18n.num
    print(f"# {t('Docs audit - {as_of}', as_of=args.as_of)}\n\n{t('Scanned {count} Markdown files.', count=num(count))}\n")
    total = 0
    for check, items in found.items():
        total += len(items)
        print(f"## {t(check.capitalize())} ({num(len(items))})\n")
        print("\n".join(f"- {pc.inline(x)}" for x in items) if items else t("None"))
        print()
    if waiting:
        print(f"## {t('Waiting for period close ({count}, not counted)', count=num(len(waiting)))}\n")
        print("\n".join(f"- {pc.inline(x)}" for x in waiting))
        print()
    print(t("**Total findings: {total}**", total=num(total)))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
