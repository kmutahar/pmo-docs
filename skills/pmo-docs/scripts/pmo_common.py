"""Shared helpers for the pmo-docs scripts: Python check, config merge, file lookup, front matter, registers."""
import sys

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True

import argparse
import contextlib
import copy
import datetime
import hashlib
import html
import io
import math
import os
import re
import shutil
import unicodedata
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts" / "_vendor"))
import yaml  # noqa: E402  (vendored, loaded only with safe_load and the SafeLoader subclass below)
import yaml.composer  # noqa: E402
import yaml.constructor  # noqa: E402

SCHEMA_VERSION = 2
CONFIG = Path("pmo/config.yaml")
# fields read, in order, for an entry's label in duplicate-id messages (the first one set wins)
LABEL_FIELDS = ("title", "text", "name", "item", "summary", "deliverable")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
STAGES = ("pre-project", "active", "closing", "closed")
LANG_CODE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})?")
BACKSLASH = chr(92)
FRONT_MATTER = re.compile(r"\A---[ \t]*\n(?:(.*?)\n)?---[ \t]*(?:\n|\Z)", re.S)


def add_project_arg(parser):
    parser.add_argument("--project", default=".", help="project root (default: current folder)")


def read(path):
    """Read a UTF-8 text file. A BOM is dropped when a document is read and written back."""
    return Path(path).read_text(encoding="utf-8-sig")


def write(path, text):
    """Write UTF-8 text through a temp file, so a crash leaves the old file whole. A symlink is followed; the file's mode and its CRLF line endings stay."""
    path = Path(path).resolve()
    try:
        with path.open("r+b") as fh:  # r+ also refuses a read-only file, which os.replace would not
            old = fh.read()
    except FileNotFoundError:
        old = None
    if old and "\r\n" not in text and 0 < old.count(b"\n") == old.count(b"\r\n"):
        text = text.replace("\n", "\r\n")
    tmp = path.with_name(f".{path.name}.{os.urandom(4).hex()}.tmp")
    with tmp.open("xb") as fh:  # x: never over a file we did not make
        try:
            if old is not None:
                shutil.copymode(path, tmp)  # before the text goes in: a private file stays private
            fh.write(text.encode("utf-8"))
            fh.close()
            os.replace(tmp, path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise


def merge(base, over):
    """Maps merge, anything else replaces, None removes a map entry."""
    out = copy.deepcopy(base)
    for k, v in over.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def outside(root, *parts):
    """resolve() follows symlinks and '..', so this catches a committed symlink or '..' out of the project, or into .git."""
    root_r = Path(root).resolve()
    try:
        rel = (root_r / Path(*parts)).resolve().relative_to(root_r)
    except ValueError:
        return True
    return ".git" in rel.parts


def check_inside(root, rel):
    if outside(root, rel):
        print(f"{rel}: must stay inside the project", file=sys.stderr)
        sys.exit(2)


def md_files(root, base):
    """The `*.md` files under `base` that are real files inside the project (no symlink out, none through .git), sorted."""
    return [p for p in sorted(Path(base).rglob("*.md")) if p.is_file() and not p.is_symlink() and not outside(root, p)]


def bad_title_chars(title):
    """The first character of a --title that a shell would act on (control character or one of `$;&|<>), or None."""
    return next((c for c in title if c in "`$;&|<>" or unicodedata.category(c) == "Cc"), None)


def safe_write(root, rel, text):
    check_inside(root, rel)
    write(Path(root) / rel, text)


def enum_source_ok(v) -> bool:
    """True for an `enums` value of the form {from: text, extra: [text, ...]} (extra optional)."""
    return (isinstance(v, dict) and isinstance(v.get("from"), str) and set(v) <= {"from", "extra"}
            and (v.get("extra") is None or isinstance(v["extra"], list) and all(isinstance(x, str) for x in v["extra"])))


def _has_path(cfg, dotted) -> bool:
    for key in dotted.split("."):
        if not isinstance(cfg, dict) or key not in cfg:
            return False
        cfg = cfg[key]
    return True


def unset_settings(cfg, paths) -> list[str]:
    """The dotted config paths that neither the config nor the defaults have. A default the project turned off with null is gone from cfg, but known."""
    missing = [p for p in paths if not _has_path(cfg, p)]
    if not missing:
        return []
    defaults = yaml.safe_load(read(SKILL / "assets" / "config.default.yaml"))
    return [p for p in missing if not _has_path(defaults, p)]


def config_type_errors(cfg) -> list[str]:
    """Type checks on cfg: project, registers, vocab, doc_types. Returns list of messages without prefix."""
    errors = []
    if not isinstance(cfg.get("project"), dict):
        errors.append("project must be a map")
    elif "id_width" in cfg["project"]:
        w = cfg["project"]["id_width"]
        if type(w) is not int or not 0 <= w <= 9:
            errors.append("project.id_width must be a whole number from 0 to 9 (0 = ids not padded)")
    if isinstance(cfg.get("project"), dict):
        age = cfg["project"].get("overdue_after_days")
        if age is not None and (type(age) is not int or age < 0):
            errors.append("project.overdue_after_days must be a whole number of days, 0 or more, or null (off)")
        for key, minimum, desc in (
            ("rag_red_task_count", 1, "a whole number, 1 or more"),
            ("rag_amber_milestone_days", 0, "a whole number of days, 0 or more"),
            ("rag_amber_budget_over_percent", 0, "a whole number percent, 0 or more"),
        ):
            val = cfg["project"].get(key)
            if val is not None and (type(val) is not int or val < minimum):
                errors.append(f"project.{key} must be {desc}")

    for name, r in cfg.get("registers", {}).items():
        if not isinstance(r, dict):
            continue
        fval = r.get("file")
        if not isinstance(fval, str) or not fval.strip():
            errors.append(f"registers.{name}.file must be non-empty text")
        if "prefix" in r and not isinstance(r["prefix"], str):
            errors.append(f"registers.{name}.prefix must be text")
        for k in ("fields", "dates", "months", "numbers", "closed", "done", "blocked", "active", "accepted", "pending", "gone"):
            if k in r:
                val = r[k]
                if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                    errors.append(f"registers.{name}.{k} must be a list of text")
        if "enums" in r:
            val = r["enums"]
            if not isinstance(val, dict) or not all(isinstance(v, str) or enum_source_ok(v) for v in val.values()):
                errors.append(f"registers.{name}.enums must be a map of text or of {{from: text, extra: [text, ...]}}")

    for k, v in cfg.get("vocab", {}).items():
        if not isinstance(v, list):
            errors.append(f"vocab.{k} must be a list")

    for dtype, dt in cfg.get("doc_types", {}).items():
        if not isinstance(dt, dict):
            errors.append(f"doc_types.{dtype} must be a map")
            continue
        for k in ("name", "title", "template", "family"):
            if k in dt:
                val = dt[k]
                if not isinstance(val, str):
                    errors.append(f"doc_types.{dtype}.{k} must be text")
                elif k in ("name", "title"):
                    if "/" in val or BACKSLASH in val or val == "..":
                        errors.append(f"doc_types.{dtype}.{k} must not contain a slash or a backslash")
        if "stale_days" in dt:
            val = dt["stale_days"]
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                errors.append(f"doc_types.{dtype}.stale_days must be a number")
        if "quoted_settings" in dt:
            val = dt["quoted_settings"]
            if not isinstance(val, list) or not all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+", x) for x in val):
                errors.append(f"doc_types.{dtype}.quoted_settings must be a list of dotted config paths (for example vocab.risk_level)")
            else:
                errors.extend(f"doc_types.{dtype}.quoted_settings: unknown config section in {x}" for x in val if x.split(".")[0] not in cfg)

    return errors


class _StrictLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        event = self.peek_event()
        if getattr(event, "anchor", None) is not None:
            raise yaml.composer.ComposerError(None, None, "anchors and aliases are not allowed", event.start_mark)
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        if isinstance(node, yaml.MappingNode):
            seen = set()
            for key_node, _ in node.value:
                if key_node.tag == "tag:yaml.org,2002:merge":
                    raise yaml.constructor.ConstructorError(None, None, "merge keys (<<) are not allowed", key_node.start_mark)
                key = self.construct_object(key_node, deep=True)
                try:
                    hash(key)
                except TypeError:
                    continue
                if key in seen:
                    raise yaml.constructor.ConstructorError(None, None, f"found a repeated key {key!r}", key_node.start_mark)
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load_yaml(text):
    """Parse YAML with _StrictLoader: repeated keys, anchors, aliases and merge keys (<<) are refused."""
    loader = _StrictLoader(text)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def drop_default_leftovers(cfg, mine):
    """Remove entries that came from the skill's defaults and no longer fit the project: a field-keyed entry for a field the project's own `fields` list lacks, a ref to a removed register. Entries the project wrote stay, so typos still error."""
    mine_regs = mine.get("registers") if isinstance(mine.get("registers"), dict) else {}
    for n, r in cfg["registers"].items():
        if not isinstance(r, dict):
            continue
        mr = mine_regs.get(n) if isinstance(mine_regs.get(n), dict) else {}
        fields = mr.get("fields") if isinstance(mr.get("fields"), list) else None
        for k in ("defaults", "enums", "refs"):
            mine_k = mr.get(k) if isinstance(mr.get(k), dict) else {}
            if isinstance(r.get(k), dict):
                for f in [f for f in r[k] if f not in mine_k and fields is not None and f not in fields]:
                    del r[k][f]
        if isinstance(r.get("refs"), dict):
            mine_refs = mr.get("refs") if isinstance(mr.get("refs"), dict) else {}
            for f, t in list(r["refs"].items()):
                targets = t if isinstance(t, list) else [t]
                if f not in mine_refs and any(isinstance(x, str) and x not in cfg["registers"] for x in targets):
                    del r["refs"][f]
        if fields is not None:
            for k in ("dates", "months", "numbers"):
                if k not in mr and isinstance(r.get(k), list):
                    r[k] = [f for f in r[k] if f in fields]


def load_config(root=".", must_exist=True):
    """Skill defaults merged with the project's pmo/config.yaml. Exits 2 on a newer schema_version, missing/invalid config, or paths that leave the project."""
    cfg = yaml.safe_load(read(SKILL / "assets" / "config.default.yaml"))
    required_paths = list(cfg["paths"])
    f = Path(root) / CONFIG
    if not f.exists():
        if must_exist:
            print(f"{root}: no pmo/config.yaml here; run setup.py first, or pass --project", file=sys.stderr)
            sys.exit(2)
    else:
        try:
            text = read(f)
            mine = load_yaml(text) or {}
        except UnicodeDecodeError:
            print(f"{f}: not valid UTF-8 text", file=sys.stderr)
            sys.exit(2)
        except (yaml.YAMLError, ValueError) as e:
            first_line = str(e).splitlines()[0] if str(e).splitlines() else str(e)
            print(f"{f}: not valid YAML: {first_line}", file=sys.stderr)
            sys.exit(2)
        except OSError as e:
            first_line = str(e).splitlines()[0] if str(e).splitlines() else str(e)
            print(f"{f}: cannot be read ({first_line})", file=sys.stderr)
            sys.exit(2)
        if not isinstance(mine, dict):
            print(f"{f}: must be a YAML map of keys, got {type(mine).__name__}", file=sys.stderr)
            sys.exit(2)
        v = mine.get("schema_version", 1)
        if type(v) is not int or v < 1:
            print(f"{f}: schema_version must be a whole number of 1 or more (got {v!r})", file=sys.stderr)
            sys.exit(2)
        elif v > SCHEMA_VERSION:
            print(f"{f}: schema_version {v!r} is newer than this skill knows ({SCHEMA_VERSION}). Update the skill.", file=sys.stderr)
            sys.exit(2)  # 2, not 1: callers read 1 as "findings"
        cfg = merge(cfg, mine)
        if isinstance(cfg.get("registers"), dict):
            drop_default_leftovers(cfg, mine)
        if v < 2 and isinstance(cfg.get("project"), dict) and "id_width" not in (mine.get("project") or {}):
            cfg["project"]["id_width"] = 0  # a schema 1 project has unpadded ids; the default width 3 starts at schema 2
    for key in ("paths", "registers", "doc_types", "vocab"):  # `paths: null` removes the key, a list or text is not a map
        if not isinstance(cfg.get(key), dict):
            print(f"{f}: `{key}` must be a map", file=sys.stderr)
            sys.exit(2)

    for key in required_paths:
        if key not in cfg["paths"]:
            print(f"{f}: paths.{key} is missing", file=sys.stderr)
            sys.exit(2)

    errs = [f"ERROR config: {e}" for e in config_type_errors(cfg)]

    def is_outside(*parts):
        return outside(root, *parts)

    bad = [f"paths.{k}: {p!r}" for k, p in cfg["paths"].items() if not isinstance(p, str) or not p or is_outside(p)]
    for n, r in cfg["registers"].items():
        if not isinstance(r, dict):
            continue  # render_views.config_errors reports it
        for k, kind in (("file", "registers"), ("view", "views")):
            x, base = r.get(k), cfg["paths"].get(kind)
            if k in r and (not isinstance(x, str) or Path(x).name in ("", "..") or Path(x).name != x
                           or (isinstance(base, str) and base and is_outside(base, x))):
                bad.append(f"registers.{n}.{k}: {x!r}")
    for lang in (cfg.get("languages") or {}):  # glossary and names files are read by docs_audit and team_review
        for k, get in (("glossary", glossary_path), ("names", names_path)):
            x = get(cfg, lang)
            if x and (Path(x).is_absolute() or is_outside(x)):
                bad.append(f"languages.{lang}.{k}: {x!r}")
    if bad:
        errs.append(f"{f}: these must stay inside the project (no absolute paths, '..', symlinks out or '.git'; register file and view bare file names): {'; '.join(bad)}")
    if errs:
        try:  # also report the other config problems at once; a config too broken for these checks reports the ones above
            import render_views  # imported here because it imports this module
            errs += ["ERROR " + e for e in render_views.config_errors(cfg, root=root)]
        except Exception:
            pass
        print("\n".join(errs), file=sys.stderr)
        sys.exit(2)
    return cfg


def find_asset(root, cfg, kind, name):
    """(path, 'project' | 'skill') for a template or playbook: the project's file wins over the skill's default."""
    p = Path(name)
    if "\\" in name or p.is_absolute() or ".." in p.parts:
        raise ValueError(f"invalid asset name {name!r}")
    if p.parts and p.parts[0] == "stacks":
        if len(p.parts) != 2 or not p.parts[1].endswith(".md"):
            raise ValueError(f"invalid stack asset name {name!r}")
        stack = p.parts[1][:-3]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", stack):
            raise ValueError(f"invalid stack asset name {name!r}")
    if outside(root, cfg["paths"][kind], name):
        raise ValueError(f"asset leaves project: {name!r}")
    mine = Path(root) / cfg["paths"][kind] / name
    if mine.exists():
        return mine, "project"
    if kind == "playbooks":
        return SKILL / "references" / name, "skill"
    return SKILL / "assets" / kind / name, "skill"


def split_front_matter(text, strict=False):
    """(front matter dict or None when absent, body). Invalid YAML, or YAML that is not a map, gives {}, or raises yaml.YAMLError when strict."""
    # shortcut: pc.read() uses Path.read_text(), which normalises \r\n to \n across all callers
    m = FRONT_MATTER.match(text)
    if not m:
        return None, text
    try:
        fm = yaml.safe_load(m.group(1) or "") or {}
        if not isinstance(fm, dict):
            raise yaml.YAMLError("front matter is not a map of keys")
        return fm, text[m.end():]
    except (yaml.YAMLError, ValueError) as e:
        if strict:
            if isinstance(e, yaml.YAMLError):
                raise e
            raise yaml.YAMLError(str(e))
        return {}, text[m.end():]


def languages(cfg) -> dict:
    """{'draft': 'en', 'translations': ['xx'], 'info': {code: block}} from cfg['languages']. A missing or empty block gives English only; translations holds valid, non-repeated language codes different from draft; 'info' holds the draft code and every translation code (an absent block is {})."""
    block = cfg.get("languages") if isinstance(cfg, dict) else None
    if not isinstance(block, dict):
        block = {}
    draft = block.get("draft")
    if not isinstance(draft, str) or not draft:
        draft = "en"
    raw_trans = block.get("translations")
    translations = []
    seen = set()
    if isinstance(raw_trans, list):
        for t in raw_trans:
            if isinstance(t, str) and LANG_CODE.fullmatch(t) and t != draft and t not in seen:
                translations.append(t)
                seen.add(t)
    codes = [draft] + translations
    info = {}
    for c in codes:
        val = block.get(c)
        info[c] = copy.deepcopy(val) if isinstance(val, dict) else {}
    return {"draft": draft, "translations": translations, "info": info}


def _doc_type(cfg, doc_type):
    """The doc_types.<type> map, or None when doc_types or the type is not a map."""
    dt = cfg.get("doc_types")
    info = dt.get(doc_type) if isinstance(dt, dict) else None
    return info if isinstance(info, dict) else None


def type_translations(cfg, doc_type) -> list[str]:
    """doc_types.<type>.translations if the key is present (a list, [] = none), else languages.translations."""
    dt_info = _doc_type(cfg, doc_type)
    if dt_info and "translations" in dt_info:
        val = dt_info.get("translations")
        return list(val) if isinstance(val, list) else []
    return languages(cfg)["translations"]


def register_prefixes(cfg) -> list[str]:
    """Non-empty register prefixes from cfg (or defaults), longest first then alphabetical."""
    regs = cfg.get("registers") if isinstance(cfg, dict) else None
    if not isinstance(regs, dict):
        regs = {}
    prefixes = [r["prefix"] for r in regs.values() if isinstance(r, dict) and isinstance(r.get("prefix"), str) and r["prefix"]]
    if not prefixes:
        prefixes = ["T", "GL", "M", "R", "I", "A", "D", "DEC", "CR", "ACT", "MTG", "TM"]
    return sorted(set(prefixes), key=lambda x: (-len(x), x))


def translate_flag(cfg, doc_type) -> str:
    """doc_types.<type>.translate, default 'in-period'."""
    dt_info = _doc_type(cfg, doc_type)
    if dt_info:
        val = dt_info.get("translate")
        if val is not None:
            return str(val)
    return "in-period"


def translation_rel(doc_rel: str, lang: str) -> str:
    """'a/b.md' -> 'a/b.xx.md'. ValueError when doc_rel does not end in '.md'."""
    if not doc_rel.endswith(".md"):
        raise ValueError(f"doc_rel must end in '.md': {doc_rel!r}")
    return doc_rel[:-3] + f".{lang}.md"


def body_hash(text: str) -> str:
    """8 hex characters of the SHA-256 of the document body: front matter removed (split_front_matter), HTML comments removed, every line right-stripped, blank lines dropped, lines joined with one newline, UTF-8."""
    _, body = split_front_matter(text)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    lines = [ln.rstrip() for ln in body.splitlines()]
    non_blank = [ln for ln in lines if ln]
    joined = "\n".join(non_blank)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:8]


def glossary_path(cfg, lang: str) -> str | None:
    """The language's glossary path as written in the config, or None without one."""
    langs = cfg.get("languages") if isinstance(cfg, dict) else None
    block = langs.get(lang) if isinstance(langs, dict) else None
    g = block.get("glossary") if isinstance(block, dict) else None
    return g if isinstance(g, str) and g.strip() else None


def names_path(cfg, lang: str) -> str | None:
    """The language's names file path as written in the config, or None without one."""
    langs = cfg.get("languages") if isinstance(cfg, dict) else None
    block = langs.get(lang) if isinstance(langs, dict) else None
    n = block.get("names") if isinstance(block, dict) else None
    return n if isinstance(n, str) and n.strip() else None


def doc_type(text):
    """A document's type is its front-matter `type` (a string), or None."""
    t = (split_front_matter(text)[0] or {}).get("type")
    return t if isinstance(t, str) else None


def load_register(root, cfg, name):
    """Entries of one register; a missing register or file is an empty list."""
    reg = cfg["registers"].get(name)
    f = Path(root) / cfg["paths"]["registers"] / reg["file"] if reg else None
    if not f or not f.exists():
        return []
    data = load_yaml(read(f))
    if data is None:
        return []
    if not isinstance(data, dict) or name not in data:
        msg = f"{f.name}: top key must be {name}:"
        raise ValueError(msg)
    entries = data.get(name) or []
    if isinstance(entries, list):
        apply_defaults(reg, entries)
    return entries


def apply_defaults(reg, entries):
    """Fills registers.<name>.defaults into every entry (map) that leaves the field out."""
    defaults = reg.get("defaults") if isinstance(reg.get("defaults"), dict) else {}
    for e in entries:
        if isinstance(e, dict):
            for k, v in defaults.items():
                e.setdefault(k, v)


def to_date(v):
    if not v:
        return None
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    s = str(v)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError(f"not a YYYY-MM-DD date: {v!r}")
    return datetime.date.fromisoformat(s)


def as_of(s):
    """Strict YYYY-MM-DD argparse type for --as-of."""
    if not isinstance(s, str) or not s:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {s!r}")
    try:
        return to_date(s)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from e


# Link destinations are allowlisted: only http(s), mailto, #anchors and relative paths survive.
# At most _DEST_CAP characters are read, so a long text stays fast; one that shows no scheme by then counts as unsafe.
_DEST_CAP = 2000
_LINK_DEST = re.compile(r"\]\((?=([^)]{0,%d}))" % _DEST_CAP)
_REF_DEF = re.compile(r"\[(?:\\.|[^\\\[\]]){0,999}\]:(?=(.{0,%d}))" % _DEST_CAP)  # 999: the longest label CommonMark accepts
_SAFE_SCHEMES = ("http", "https", "mailto")


def _unsafe_dest(dest: str) -> bool:
    """True when the destination starts with a scheme outside the allowlist, after entities are decoded and backslashes, white space and control characters removed."""
    d = "".join(c for c in html.unescape(dest) if c.isprintable() and not c.isspace() and c != BACKSLASH).lower()
    m = re.match(r"[a-z][a-z0-9+.-]*:", d)
    return m.group(0)[:-1] not in _SAFE_SCHEMES if m else len(dest) == _DEST_CAP


def _defang_links(s: str) -> str:
    s = _LINK_DEST.sub(lambda m: "]\\(" if _unsafe_dest(m.group(1)) else m.group(0), s)
    return _REF_DEF.sub(lambda m: "\\" + m.group(0) if _unsafe_dest(m.group(1)) else m.group(0), s)


def cell(v):
    """A value as one Markdown table cell: lists joined, `<` written as `&lt;` (so raw HTML and comments stay text), dangerous link schemes defanged, pipes escaped (and the backslashes right before one), carriage returns and newlines flattened."""
    if v is None or v == "":
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(cell(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(f"{cell(k)}: {cell(x)}" for k, x in v.items())
    s = _defang_links(str(v).replace("\r\n", " ").replace("\r", " ").replace("\n", " ").replace("<", "&lt;"))
    return re.sub(r"(?<!\\)(\\*)\|", lambda m: m.group(1) * 2 + "\\|", s)


def inline(v):
    """A value as one line of text: any run of white space becomes one space, `<` becomes `&lt;`, dangerous link schemes defanged."""
    return _defang_links(" ".join(str(v).split()).replace("<", "&lt;"))


def week_start(cfg) -> int:
    """0 for Monday ... 6 for Sunday, from project.week_start (default monday). ValueError on an unknown name."""
    ws = cfg.get("project", {}).get("week_start", "monday") if isinstance(cfg.get("project"), dict) else "monday"
    if ws is None:
        ws = "monday"
    if not isinstance(ws, str) or ws.lower() not in WEEKDAYS:
        raise ValueError(f"unknown week_start: {ws!r}")
    return WEEKDAYS.index(ws.lower())


def week_of(day: datetime.date, start: int) -> str:
    """'YYYY-Www' of the week holding `day`: the ISO week of that week's fourth day."""
    if not 0 <= start <= 6:
        raise ValueError(f"start weekday must be 0..6, got {start}")
    offset = (day.weekday() - start) % 7
    first_day = day - datetime.timedelta(days=offset)
    fourth_day = first_day + datetime.timedelta(days=3)
    iso_year, iso_week, _ = fourth_day.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def period_range(period: str, start: int) -> tuple[datetime.date, datetime.date]:
    """First and last day (inclusive) of 'YYYY-MM' or 'YYYY-Www'. ValueError for anything else, including a week 53 in a 52-week year."""
    if not 0 <= start <= 6:
        raise ValueError(f"start weekday must be 0..6, got {start}")
    if m := re.fullmatch(r"([0-9]{4})-(0[1-9]|1[0-2])", period):
        year, month = int(m.group(1)), int(m.group(2))
        first = datetime.date(year, month, 1)
        if month == 12:
            last = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
        else:
            last = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)
        return first, last
    if m := re.fullmatch(r"([0-9]{4})-W(0[1-9]|[1-4][0-9]|5[0-3])", period):
        year, week = int(m.group(1)), int(m.group(2))
        iso_weekday = ((start + 3) % 7) + 1
        fourth = datetime.date.fromisocalendar(year, week, iso_weekday)
        first = fourth - datetime.timedelta(days=3)
        last = first + datetime.timedelta(days=6)
        return first, last
    raise ValueError(f"invalid period {period!r}; use YYYY-MM or YYYY-Www")


def resolve_period(period: str | None, week: bool, as_of: datetime.date, start: int) -> str:
    """The period a command means: the given one (validated, same regex as where.py today), else the week of as_of (week=True), else as_of's month."""
    if period:
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2]|W(0[1-9]|[1-4][0-9]|5[0-3]))", period):
            raise ValueError(f"invalid period {period!r}; use YYYY-MM or YYYY-Www")
        return period
    if week:
        return week_of(as_of, start)
    return as_of.strftime("%Y-%m")


def subproject_error(cfg, doc_type: str, subproject: str | None) -> str | None:
    """Why `subproject` cannot be used with this doc type, or None. A per_subproject type needs one of the configured ids; any other type takes none."""
    info = cfg.get("doc_types", {}).get(doc_type, {})
    ids = sorted(cfg.get("subprojects") or {})
    if not info.get("per_subproject"):
        return f"doc type `{doc_type}` is not per sub-project (set doc_types.{doc_type}.per_subproject: true)" if subproject else None
    if subproject is None:
        return f"doc type `{doc_type}` is per sub-project; pass --subproject ID ({', '.join(ids)})"
    return None if subproject in ids else f"unknown sub-project {subproject!r}; known: {', '.join(ids)}"


def for_subproject(cfg, data: dict[str, list[dict]], subproject: str) -> dict[str, list[dict]]:
    """data with each register that has a `subproject` field cut to the entries tagged with that id; other registers stay whole."""
    return {r: [e for e in es if e.get("subproject") == subproject] if "subproject" in (cfg["registers"].get(r, {}).get("fields") or []) else es
            for r, es in data.items()}


def doc_rel_path(cfg, doc_type: str, period: str, as_of: datetime.date, title: str | None = None, subproject: str | None = None) -> str:
    """'<paths.documents>/<name>' with {title}, {period}, {date} and {subproject} filled, as where.py does today."""
    info = cfg.get("doc_types", {}).get(doc_type, {})
    doc_title = title if title is not None else info.get("title", "")
    pattern = info.get("name", "{title}.md")
    doc_file = pattern.replace("{title}", doc_title).replace("{period}", period).replace("{date}", str(as_of)).replace("{subproject}", subproject or "")
    return f"{cfg['paths']['documents']}/{doc_file}"


def is_number(v):
    """True for a finite int or float (not a bool)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def in_project_currency(row, field, cfg):
    """row[field] in the project currency: times the row's own `rate`, else project.exchange_rates for its currency; unchanged for no currency or the project currency. None when the field is empty, not a number, or has no rate."""
    v = row.get(field)
    if not is_number(v):
        return None
    project = cfg.get("project") or {}
    cur = row.get("currency")
    if cur in (None, "") or cur == project.get("currency"):
        return v
    rate = row.get("rate") if row.get("rate") not in (None, "") else (project.get("exchange_rates") or {}).get(cur)
    return v * rate if is_number(rate) else None


def fmt_amount(v):
    """A number rounded to 2 decimals, without a trailing .00 (150.0 -> 150, 1.5 -> 1.5)."""
    v = round(v, 2)
    return str(int(v)) if v == int(v) else str(v)


def md_table(headers: list[str], rows: list[list]) -> str:
    """A pipe table: '| a | b |', '|---|---|', one line per row, every header and cell through cell(). No rows gives one row whose first cell is 'None' and the rest empty (SKILL.md, Empty tables). Ends with a newline."""
    rows = rows or [["None"] + [""] * (len(headers) - 1)]
    out = ["| " + " | ".join(cell(h) for h in headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def roster_names(root, cfg) -> dict[str, str]:
    """slug -> name from the roster register; {} when there is none."""
    try:
        entries = load_register(root, cfg, "roster")
    except ValueError:
        return {}
    return {r["slug"]: r["name"] for r in entries if isinstance(r, dict) and r.get("slug") and r.get("name")}


def person(value, names: dict[str, str]) -> str:
    """A slug, a list of slugs or free text as display text: slugs become names, other text is kept, lists are joined with ', ', empty is 'not set'."""
    if value is None or value == "" or value == []:
        return "not set"
    if isinstance(value, list):
        items = [names.get(x, str(x)) for x in value if x is not None and x != ""]
        return ", ".join(items) if items else "not set"
    if isinstance(value, str):
        val = value.strip()
        if not val:
            return "not set"
        return names.get(value, value)
    return names.get(str(value), str(value))


def statuses(cfg, register: str, key: str) -> list[str]:
    """registers.<register>.<key> (closed, blocked, active, pending) as a list; [] when absent."""
    reg = cfg.get("registers", {}).get(register, {}) if isinstance(cfg.get("registers"), dict) else {}
    if not isinstance(reg, dict):
        return []
    val = reg.get(key)
    if isinstance(val, list):
        return val
    if val is None:
        return []
    return [val]


def project_int(cfg, key, default, minimum=0) -> int:
    """Whole-number project setting >= minimum, or default when missing, null or invalid."""
    proj = cfg.get("project") if isinstance(cfg, dict) else None
    val = proj.get(key) if isinstance(proj, dict) else None
    return val if type(val) is int and val >= minimum else default


def rag(cfg, as_of: datetime.date, tasks, milestones=(), issues=(), risks=()) -> tuple[str, str]:
    """(value from vocab.rag, one-line reason). The weekly-status rule:
    red   - a task of the top priority (vocab.priority_order[0]) is blocked or overdue; or a milestone is overdue;
            or project.rag_red_task_count (default 3) or more tasks are blocked or overdue
    amber - any task is blocked or overdue; or an open issue whose severity is one of the two last values of
            vocab.issue_severity; or an open risk whose impact is the last value of vocab.risk_level;
            or a milestone not closed and due within project.rag_amber_milestone_days (default 7) days after as_of
    green - none of these
    overdue = not closed and due < as_of; blocked = status in registers.tasks.blocked.
    vocab.rag is read by position: [0] green, [1] amber, [2] red.
    The reason names the first rule that matched and up to three ids, e.g. 'top-priority task T-001 is overdue'."""
    rag_vocab = cfg.get("vocab", {}).get("rag") or ["green", "amber", "red"]
    green_val = rag_vocab[0]
    amber_val = rag_vocab[1] if len(rag_vocab) > 1 else "amber"
    red_val = rag_vocab[2] if len(rag_vocab) > 2 else "red"
    red_task_count = project_int(cfg, "rag_red_task_count", 3, 1)
    due_soon_days = project_int(cfg, "rag_amber_milestone_days", 7, 0)

    task_closed = statuses(cfg, "tasks", "closed")
    task_blocked = statuses(cfg, "tasks", "blocked")
    ms_closed = statuses(cfg, "milestones", "closed")
    issue_closed = statuses(cfg, "issues", "closed")
    risk_closed = statuses(cfg, "risks", "closed")

    def _safe_date(v):
        try:
            return to_date(v)
        except (ValueError, TypeError):
            return None

    def _is_overdue(e):
        d = _safe_date(e.get("due"))
        return d is not None and d < as_of

    prio_order = cfg.get("vocab", {}).get("priority_order") or []
    top_pri = prio_order[0] if prio_order else None

    def say(noun, ids, verb, rest):
        """'task T-001, T-002 are overdue': plural noun and verb when there is more than one id; at most three ids."""
        many = len(ids) > 1
        return f"{noun}{'s' if many else ''} {', '.join(str(x) for x in ids[:3])} {({'is': 'are', 'has': 'have'}[verb] if many else verb)} {rest}"

    def open_(t):
        return t.get("status") not in task_closed

    # Red rules
    # shortcut: direct list comprehensions kept over a shared helper to keep each rule explicit and avoid abstraction
    top = [t for t in tasks if top_pri is not None and t.get("priority") == top_pri and open_(t)]
    top_overdue = [t["id"] for t in top if _is_overdue(t)]
    if top_overdue:
        return red_val, say("top-priority task", top_overdue, "is", "overdue")
    top_blocked = [t["id"] for t in top if t.get("status") in task_blocked]
    if top_blocked:
        return red_val, say("top-priority task", top_blocked, "is", "blocked")

    ms_overdue = [m["id"] for m in milestones if m.get("status") not in ms_closed and _is_overdue(m)]
    if ms_overdue:
        return red_val, say("milestone", ms_overdue, "is", "overdue")

    all_bad_tasks = [t["id"] for t in tasks if open_(t) and (t.get("status") in task_blocked or _is_overdue(t))]
    if len(all_bad_tasks) >= red_task_count:
        return red_val, f"{red_task_count} or more tasks are blocked or overdue ({', '.join(str(x) for x in all_bad_tasks[:3])})"

    # Amber rules
    any_overdue = [t["id"] for t in tasks if open_(t) and _is_overdue(t)]
    if any_overdue:
        return amber_val, say("task", any_overdue, "is", "overdue")
    any_blocked = [t["id"] for t in tasks if open_(t) and t.get("status") in task_blocked]
    if any_blocked:
        return amber_val, say("task", any_blocked, "is", "blocked")

    issue_sev = cfg.get("vocab", {}).get("issue_severity") or []
    target_sev = set(issue_sev[-2:])
    bad_issues = [i["id"] for i in issues if i.get("status") not in issue_closed and i.get("severity") in target_sev]
    if bad_issues:
        return amber_val, say("open issue", bad_issues, "has", "high severity")

    risk_levels = cfg.get("vocab", {}).get("risk_level") or []
    target_risk = risk_levels[-1] if risk_levels else None
    bad_risks = [r["id"] for r in risks if target_risk is not None and r.get("status") not in risk_closed and r.get("impact") == target_risk]
    if bad_risks:
        return amber_val, say("open risk", bad_risks, "has", "high impact")

    soon_ms = [m["id"] for m in milestones if m.get("status") not in ms_closed
               and (d := _safe_date(m.get("due"))) is not None and as_of <= d <= as_of + datetime.timedelta(days=due_soon_days)]
    if soon_ms:
        return amber_val, say("milestone", soon_ms, "is", f"due within {due_soon_days} days")

    return green_val, "all entries on track"


def id_width(cfg):
    """project.id_width: the minimum digits of an id number (0 = not padded)."""
    w = (cfg.get("project") or {}).get("id_width", 0) if isinstance(cfg, dict) else 0
    return w if type(w) is int and w >= 0 else 0


def unpadded(rid, width):
    """The padded form of rid when its number has fewer digits than width, else None. rid is 'PREFIX-digits'."""
    m = re.fullmatch(r"(.+)-([0-9]+)", rid) if isinstance(rid, str) else None
    return f"{m[1]}-{m[2].zfill(width)}" if m and len(m[2]) < width else None


def id_num(tid):
    """First number inside an id string, or 0 when there is none."""
    m = re.search(r"[0-9]+", str(tid))
    return int(m.group()) if m else 0


LAUNCHER = SKILL / "assets" / "starter" / "bin" / "pmo"
# files an update may add; never overwritten
INBOX_FILES = (
    ("pmo/inbox/.gitignore", "*\n!.gitignore\n!.ignore\n"),  # the user's drop folder for chat exports and notes: the folder stays, its contents are never committed
    ("pmo/inbox/.ignore", "!*\n"),  # ripgrep, fd and agent search tools read .ignore after .gitignore: "!*" shows the files to them
)


def add_safe_files(root, write=True):
    """[(verb, rel)] for the inbox files and the `.me` entry of pmo/.gitignore: created, updated or kept. Nothing is overwritten; with write false nothing is written."""
    root = Path(root)
    out = []

    def put(rel, text):
        if write:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            safe_write(root, rel, text)

    for rel, text in INBOX_FILES:
        check_inside(root, rel)
        if (root / rel).exists():
            out.append(("kept", rel))
        else:
            put(rel, text)
            out.append(("created", rel))
    rel, wanted = "pmo/.gitignore", [".me"]
    check_inside(root, rel)
    if not (root / rel).exists():
        put(rel, "\n".join(wanted) + "\n")
        return out + [("created", rel)]
    existing = (root / rel).read_bytes().decode("utf-8-sig")
    eol = "\r\n" if "\r\n" in existing else "\n"
    missing = [w for w in wanted if w not in {line.strip() for line in existing.splitlines()}]
    if not missing:
        return out + [("kept", rel)]
    if write:  # append only: the user's lines, BOM and line endings stay
        with (root / rel).open("a", encoding="utf-8", newline="") as fh:
            fh.write(("" if not existing or existing.endswith("\n") else eol) + eol.join(missing) + eol)
    return out + [("updated", rel)]


def sync_launcher(root, write=True):
    """created, updated or kept: pmo/bin/pmo against the skill's launcher; with write false nothing is written."""
    dest = Path(root) / "pmo" / "bin" / "pmo"
    check_inside(root, "pmo/bin/pmo")
    if dest.exists() and dest.read_bytes() == LAUNCHER.read_bytes():
        return "kept"
    verb = "updated" if dest.exists() else "created"
    if write:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LAUNCHER, dest)
        dest.chmod(0o755)
    return verb


def requote_count(root):
    """How many register entries use old quoting; 0 when the registers cannot be read."""
    try:
        import register
        with contextlib.redirect_stderr(io.StringIO()):
            plan, _ = register.requote_plan(Path(root).resolve(), load_config(root))
    except (yaml.YAMLError, ValueError, OSError, KeyError, TypeError, AttributeError, SystemExit):
        return 0
    return sum(n for _, n, _ in plan)


def skill_version():
    """The skill's version, from the metadata of SKILL.md."""
    return str(split_front_matter(read(SKILL / "SKILL.md"))[0]["metadata"]["version"])


def own_config(root):
    """The project's own pmo/config.yaml as a map; {} when absent or unreadable (load_config reports that)."""
    try:
        mine = load_yaml(read(Path(root) / CONFIG))
    except (yaml.YAMLError, ValueError, OSError):
        return {}
    return mine if isinstance(mine, dict) else {}


def version_cmp(root):
    """-1, 0 or 1: the project's skill_version is behind, equal to or newer than the skill's. A missing or unreadable value is behind."""
    def parts(v):
        try:
            return tuple(int(p) for p in v.split("."))
        except (ValueError, AttributeError):
            return (0,)
    mine, now = parts(own_config(root).get("skill_version")), parts(skill_version())
    return (mine > now) - (mine < now)


def setup_cmd(root):
    """How to name setup.py in a message: the project launcher when the project has one."""
    return "pmo/bin/pmo setup" if (Path(root) / "pmo/bin/pmo").is_file() else "setup.py"


def set_skill_version(root):
    """Write skill_version into pmo/config.yaml as a one-line text edit that keeps the line endings (after schema_version when the key is new).
    True when written. When the edited text would not read as the old config plus the key (a config written as a flow map), nothing is written and it is False."""
    with (Path(root) / CONFIG).open("r", encoding="utf-8-sig", newline="") as fh:
        text = fh.read()
    eol = "\r\n" if "\r\n" in text else "\n"
    line = f'skill_version: "{skill_version()}"'
    new, n = re.subn(r"^skill_version:[^\r\n]*", line, text, count=1, flags=re.M)
    if not n:
        new, n = re.subn(r"^schema_version:[^\r\n]*", lambda m: m[0] + eol + line, text, count=1, flags=re.M)
    new = new if n else line + eol + text
    try:
        ok = load_yaml(new) == {**(load_yaml(text) or {}), "skill_version": skill_version()}
    except (yaml.YAMLError, ValueError, TypeError):
        ok = False
    if ok:
        safe_write(root, CONFIG.as_posix(), new)
    return ok


def run(main):
    """Run a script's main(). An unexpected error prints one line and exits 2: 1 means findings."""
    try:
        return main()
    except Exception as e:
        if os.environ.get("PMO_DEBUG"):
            raise
        print(f"ERROR {Path(sys.argv[0]).name}: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
