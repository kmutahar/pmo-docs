"""Shared helpers for the pmo-docs scripts: Python check, config merge, file lookup, front matter, registers."""
import sys

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True

import argparse
import contextlib
import copy
import datetime
import functools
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
I18N_DIR = SKILL / "assets" / "i18n"


class MissingStringsError(ValueError):
    """Raised when a non-English draft language has no shipped or project strings file."""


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
    defaults = default_config()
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
        if "entry" in dt and dt["entry"] is not None:
            val = dt["entry"]
            if not isinstance(val, str) or not val.strip():
                errors.append(f"doc_types.{dtype}.entry must be a register name")
            elif val not in cfg.get("registers", {}):
                default_regs = default_config().get("registers", {})
                if val not in default_regs:
                    errors.append(f"doc_types.{dtype}.entry: unknown register `{val}`")

    langs = cfg.get("languages")
    if isinstance(langs, dict):
        for code, block in langs.items():
            if code in ("draft", "translations") or not isinstance(block, dict):
                continue
            if "strings" in block:
                sv = block.get("strings")
                if not isinstance(sv, str) or not sv.strip() or not sv.endswith((".yaml", ".yml")):
                    errors.append(f"languages.{code}.strings `{sv}` must be a string ending in .yaml")
                elif Path(sv).is_absolute() or BACKSLASH in sv or ".." in Path(sv).parts:
                    errors.append(f"languages.{code}.strings `{sv}` must stay inside the project")
            if "decimal" in block:
                dec = block.get("decimal")
                if not isinstance(dec, str) or len(dec) != 1:
                    errors.append(f"languages.{code}.decimal `{dec}` must be a single character")

    subprojects = cfg.get("subprojects")
    if isinstance(subprojects, dict):
        for sid, block in subprojects.items():
            if not isinstance(block, dict):
                continue
            if "repo" in block and block["repo"] is not None:
                rv = block["repo"]
                if not isinstance(rv, str) or not rv.strip():
                    errors.append(f"subprojects.{sid}.repo must be non-empty text")
                elif Path(rv).is_absolute() or BACKSLASH in rv or ".." in Path(rv).parts or ".git" in Path(rv).parts:
                    errors.append(f"subprojects.{sid}.repo `{rv}` must stay inside the project")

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


@functools.lru_cache(maxsize=4)
def _load_default_config(path: Path):
    return load_yaml(read(path))


def default_config():
    """Fresh copy of assets/config.default.yaml, parsed once per path."""
    return copy.deepcopy(_load_default_config(SKILL / "assets" / "config.default.yaml"))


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


META_KEYS = ("label", "dir", "digits", "separators", "decimal", "complete")


def _merge_strings_meta(root, cfg):
    """A project strings file's meta: fills the keys its languages.<code> block leaves unset, so every script reads one set of settings."""
    langs = cfg.get("languages")
    if not isinstance(langs, dict):
        return
    for block in langs.values():
        rel = block.get("strings") if isinstance(block, dict) else None
        if not isinstance(rel, str) or not rel.strip() or outside(root, rel):
            continue
        try:
            data = load_yaml(read(Path(root) / rel))
        except (OSError, ValueError, yaml.YAMLError):
            continue  # load_i18n reports the file
        meta = data.get("meta") if isinstance(data, dict) else None
        if isinstance(meta, dict):
            for k in META_KEYS:
                if k in meta:
                    block.setdefault(k, meta[k])


def load_config(root=".", must_exist=True):
    """Skill defaults merged with the project's pmo/config.yaml. Exits 2 on a newer schema_version, missing/invalid config, or paths that leave the project."""
    cfg = default_config()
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

    _merge_strings_meta(root, cfg)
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
    for sid, block in (cfg.get("subprojects") or {}).items():
        if isinstance(block, dict) and isinstance(block.get("repo"), str) and block["repo"].strip() and is_outside(block["repo"]):
            bad.append(f"subprojects.{sid}.repo: {block['repo']!r}")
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


def is_english(lang: str | None) -> bool:
    """True when lang is absent or English (en or en-*)."""
    return not lang or str(lang).split("-")[0].lower() == "en"


def shipped_i18n_paths(lang: str) -> list[Path]:
    """Existing shipped i18n YAML files for lang, ordered base language first then region file."""
    if not lang or not isinstance(lang, str) or not LANG_CODE.fullmatch(lang):
        return []
    base = lang.split("-")[0]
    paths = []
    for code in ([base, lang] if base != lang else [lang]):
        p = I18N_DIR / f"{code}.yaml"
        if p.is_file():
            paths.append(p)
    return paths


@functools.lru_cache(maxsize=64)
def _parse_i18n_file(path: Path, mtime_ns: int, size: int) -> dict:
    raw = load_yaml(read(path))
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: strings file must be a YAML map")
    return raw


def _load_i18n_file(path: Path) -> dict:
    """Parsed strings file, cached per (path, mtime, size) so an edited file is re-read; callers get a copy."""
    st = Path(path).stat()
    return copy.deepcopy(_parse_i18n_file(Path(path), st.st_mtime_ns, st.st_size))


def shipped_i18n_meta(lang: str) -> dict:
    """Merged meta defaults from shipped i18n files for lang; {} when none exist."""
    meta = {}
    for p in shipped_i18n_paths(lang):
        data = _load_i18n_file(p)
        if isinstance(data.get("meta"), dict):
            meta.update(data["meta"])
    return meta


def languages(cfg) -> dict:
    """{'draft': 'en', 'translations': ['xx'], 'info': {code: block}} from cfg['languages']. A missing or empty block gives English only; translations holds valid, non-repeated language codes different from draft; 'info' holds the draft code and every translation code, with shipped meta: defaults overridden key by key by the project's block."""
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
        merged = shipped_i18n_meta(c)
        val = block.get(c)
        if isinstance(val, dict):
            merged.update(copy.deepcopy(val))
        info[c] = merged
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


def fmt_amount(v, i18n=None):
    """A number rounded to 2 decimals, without a trailing .00 (150.0 -> 150, 1.5 -> 1.5). Uses i18n decimal and digits when given."""
    v = round(v, 2)
    s = str(int(v)) if v == int(v) else str(v)
    if i18n is not None:
        if i18n.decimal and i18n.decimal != ".":
            s = s.replace(".", i18n.decimal)
        s = i18n.digits(s)
    return s


def md_table(headers: list[str], rows: list[list], i18n=None) -> str:
    """A pipe table: '| a | b |', '|---|---|', one line per row, every header and cell through cell(). No rows gives one row whose first cell is 'None' (localized when i18n is given) and the rest empty (SKILL.md, Empty tables). Ends with a newline."""
    empty = i18n.t("None") if i18n is not None else "None"
    rows = rows or [[empty] + [""] * (len(headers) - 1)]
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


def person(value, names: dict[str, str], i18n=None) -> str:
    """A slug, a list of slugs or free text as display text: slugs become names, other text is kept, lists are joined with ', ', empty is 'not set' (localized when i18n is given)."""
    unset = i18n.t("not set") if i18n is not None else "not set"
    if value is None or value == "" or value == []:
        return unset
    if isinstance(value, list):
        items = [names.get(x, str(x)) for x in value if x is not None and x != ""]
        return ", ".join(items) if items else unset
    if isinstance(value, str):
        val = value.strip()
        if not val:
            return unset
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


def rag(cfg, as_of: datetime.date, tasks, milestones=(), issues=(), risks=(), i18n=None) -> tuple[str, str]:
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

    def tr(key, **kw):
        return i18n.t(key, **kw) if i18n is not None else key.format(**kw)

    num = i18n.num if i18n is not None else str

    def say(one, many, ids, **kw):
        """The one-id or many-ids sentence, naming at most three ids."""
        return tr(one if len(ids) == 1 else many, ids=", ".join(str(x) for x in ids[:3]), **kw)

    def open_(t):
        return t.get("status") not in task_closed

    # Red rules
    # shortcut: direct list comprehensions kept over a shared helper to keep each rule explicit and avoid abstraction
    top = [t for t in tasks if top_pri is not None and t.get("priority") == top_pri and open_(t)]
    top_overdue = [t["id"] for t in top if _is_overdue(t)]
    if top_overdue:
        return red_val, say("top-priority task {ids} is overdue", "top-priority tasks {ids} are overdue", top_overdue)
    top_blocked = [t["id"] for t in top if t.get("status") in task_blocked]
    if top_blocked:
        return red_val, say("top-priority task {ids} is blocked", "top-priority tasks {ids} are blocked", top_blocked)

    ms_overdue = [m["id"] for m in milestones if m.get("status") not in ms_closed and _is_overdue(m)]
    if ms_overdue:
        return red_val, say("milestone {ids} is overdue", "milestones {ids} are overdue", ms_overdue)

    all_bad_tasks = [t["id"] for t in tasks if open_(t) and (t.get("status") in task_blocked or _is_overdue(t))]
    if len(all_bad_tasks) >= red_task_count:
        return red_val, tr("{count} or more tasks are blocked or overdue ({ids})", count=num(red_task_count), ids=", ".join(str(x) for x in all_bad_tasks[:3]))

    # Amber rules
    any_overdue = [t["id"] for t in tasks if open_(t) and _is_overdue(t)]
    if any_overdue:
        return amber_val, say("task {ids} is overdue", "tasks {ids} are overdue", any_overdue)
    any_blocked = [t["id"] for t in tasks if open_(t) and t.get("status") in task_blocked]
    if any_blocked:
        return amber_val, say("task {ids} is blocked", "tasks {ids} are blocked", any_blocked)

    issue_sev = cfg.get("vocab", {}).get("issue_severity") or []
    target_sev = set(issue_sev[-2:])
    bad_issues = [i["id"] for i in issues if i.get("status") not in issue_closed and i.get("severity") in target_sev]
    if bad_issues:
        return amber_val, say("open issue {ids} has high severity", "open issues {ids} have high severity", bad_issues)

    risk_levels = cfg.get("vocab", {}).get("risk_level") or []
    target_risk = risk_levels[-1] if risk_levels else None
    bad_risks = [r["id"] for r in risks if target_risk is not None and r.get("status") not in risk_closed and r.get("impact") == target_risk]
    if bad_risks:
        return amber_val, say("open risk {ids} has high impact", "open risks {ids} have high impact", bad_risks)

    soon_ms = [m["id"] for m in milestones if m.get("status") not in ms_closed
               and (d := _safe_date(m.get("due"))) is not None and as_of <= d <= as_of + datetime.timedelta(days=due_soon_days)]
    if soon_ms:
        return amber_val, say("milestone {ids} is due within {days} days", "milestones {ids} are due within {days} days", soon_ms, days=num(due_soon_days))

    return green_val, tr("all entries on track")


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


def requote_count(root, cfg=None):
    """How many register entries use old quoting; 0 when the registers cannot be read."""
    try:
        import register
        with contextlib.redirect_stderr(io.StringIO()):
            plan, _ = register.requote_plan(Path(root).resolve(), cfg if cfg is not None else load_config(root))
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


CODE_STRINGS = (
    # Empty words and common labels
    "not set", "not provided", "not recorded", "none", "None", "not accepted", "pending",
    "unassigned", "no group", "No team", "no team", "No goal", "Team", "Role", "yes", "no",
    # Months (team-checklist)
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
    # Generator sentences & sub-headings
    "**Tasks:** {done} of {total} done",
    "**Output:** {output}",
    "**Depends on:** {depends}",
    "**Owner:** {owner}",
    "**Acceptance criteria:** {acceptance}",
    "**Status:** {status} - **Due:** {due}",
    "- **Status:** {status} - **Date:** {date} - **Decided by:** {decided_by}",
    "- **Context:** {context}",
    "- **Decision:** {decision}",
    "- **Options considered:** {options}",
    "- **Consequences:** {consequences}",
    "- **Supersedes / related:** {related}",
    "Progress by sub-project", "Sub-project", "Tasks", "Done", "Blocked",
    "- No snapshot yet: every open risk and issue is listed.",
    "added, {status}", "removed from the register", "closed ({old}->{new})", "changed ({old}->{new})",
    "- No risks or issues added, closed or changed since {since}.",
    "- RAG rule: weekly-status; overdue measured at {at}; registers read on {as_of}.",
    "- Tasks counted: period {month}; completed before {month}: {count}.",
    "- No git evidence used.",
    "**Planned:** {total} tasks - **Delivered:** {delivered} ({pct}%) - **Dropped:** {dropped} - **Carried over:** {carried}",
    "**RAG:** {rag} - forecast total {forecast} vs approved total {approved}",
    "Amounts in {currency}.",
    "- `{id}` {item}: forecast {forecast} vs approved {approved} ({over} over)",
    "**Failed tests:** {failed} - **Open issues:** {issues} - **Requirements without a passing test:** {gaps}",
    "no test", "test failed", "test not run",
    "No lessons recorded in `{path}` yet. Add entries to the lessons register and regenerate.",
    "No benefits recorded in `{path}` yet. Add entries to the benefits register and regenerate.",
    "expected", "occurred", "avoided",
    "Manage closely", "Keep satisfied", "Keep informed", "Monitor",
    "No active stakeholders recorded in `{path}` yet. Add entries to the stakeholders register and regenerate.",
    "No RACI entries recorded in `{path}` yet. Add entries to the raci register and regenerate.",
    "Milestones due in the stage", "Tasks due in the stage", "{total} ({closed} closed, {open} open)",
    "Budget approved", "Budget actual", "Budget committed", "Budget forecast",
    "Open tasks", "Open tasks past their due date", "Open risks", "Open issues", "Open changes", "Forecast minus approved",
    "blocked by {ids}", "{name} - capacity {days} days", "{name} - capacity {days}",
    "covered", "failing", "not covered",
    "- **Priority:** {priority} - **Status:** {status} - **Owner:** {owner}",
    "- **Description:** {description}",
    "- **Acceptance criteria:** {acceptance}",
    "- **Source:** {source}",
    "- **Linked tasks:** {tasks}",
    "objective", "met", "not verified", "none yet", "dropped", "deferred", "not assigned",
    "General", "currency not provided",
    "**Decisions:**", "**Changes:**", "**Reporting:**", "**Definition of done:**",  # bullet labels localized in the change-request and project-charter templates
    "Registers updated", "Documents regenerated", "Decision logged", "Team informed",
    "- Planned vs delivered: {delivered} of {planned} tasks",
    "- Changes during the period: {count}",
    "- Issues and incidents: {count}",
    "Statement of work for {vendor} (`{id}`, contract reference: {ref}); this document is not a legal contract.",
    "Contract value: {value}", "Renewal: {date}",
    "Deliverable `{id}` ({title}): output {output}; objectives {objectives}.",
    # Views (render_views.py)
    "_No entries._", "_No dated entries._",
    "**Progress:** {done}/{total} closed ({pct}%). {counts}",
    "**Done without a linked test:** {items}",
    "By priority", "By sub-project", "By team and group", "Tasks by goal", "Regression pack",
    "Not on the chart (no due date)",
    "Goals", "Milestones", "Risks", "Issues", "Assumptions", "Dependencies", "Decisions",
    "Actions", "Changes", "Meetings", "Teams", "Capacity", "Objectives", "Budget", "Roster",
    "Requirements", "Tests", "Environments", "Permissions", "Facts", "Lessons", "Benefits",
    "Stakeholders", "Vendors", "Questions", "Raci", "Catalogue", "Timeline",
    "Total ({currency})", "Critical", "High", "Medium", "Low",
    "- {id}: {done} of {total} tasks done ({ids})",
    "Doc type", "Title", "Family", "Made by", "When", "Regenerate", "Stale after", "Published",
    "generator", "agent", "{days} days",
    # RAG reason (rag)
    "top-priority task {ids} is overdue",
    "top-priority tasks {ids} are overdue",
    "top-priority task {ids} is blocked",
    "top-priority tasks {ids} are blocked",
    "milestone {ids} is overdue",
    "milestones {ids} are overdue",
    "task {ids} is overdue",
    "tasks {ids} are overdue",
    "task {ids} is blocked",
    "tasks {ids} are blocked",
    "open issue {ids} has high severity",
    "open issues {ids} have high severity",
    "open risk {ids} has high impact",
    "open risks {ids} have high impact",
    "milestone {ids} is due within {days} days",
    "milestones {ids} are due within {days} days",
    "{count} or more tasks are blocked or overdue ({ids})",
    "all entries on track",
    # View-only headers; register field names come from config.default.yaml (known_english_keys)
    "total", "rating",
    # Overdue & docs_audit reports
    "Overdue - as of {as_of}",
    "Overdue tasks: {tasks}, open actions past due: {actions}, milestones due within {days} days or overdue: {milestones}, open issues: {issues}, open risks: {risks}",
    "Milestones due within {days} days or overdue",
    "Docs audit - {as_of}",
    "Scanned {count} Markdown files.",
    "Waiting for period close ({count}, not counted)",
    "**Total findings: {total}**",
    "Front matter", "Structure", "Stale", "Old", "Broken links", "Override drift",
    "Missing translations", "Translation behind", "Parity", "Glossary", "Names",
    "Registers_xref", "Registry integrity", "Strings",
)

_TPL_FENCE = re.compile(r"^ {0,3}(```|~~~).*?^ {0,3}\1[^\n]*$", re.S | re.M)


def _is_pure_slot(text: str) -> bool:
    bare = re.sub(r"\{\{.*?\}\}", "", text)
    return not re.search(r"\w", bare)


def _template_line_key(line: str):
    """Classify a non-heading, non-table template line for key extraction and localization.

    Returns ("whole", key), ("bullet", prefix, key, suffix), or None.
    """
    stripped = line.strip()
    if not stripped or stripped.startswith(">") or re.match(r"^[-*_]{3,}$", stripped):
        return None
    if re.match(r"^\*\*[^*]+:\*\*", line):
        return ("whole", stripped)
    mb = re.match(r"^(\s*- (?:\[ \] )?)(.+?)\s*$", line)
    if mb:
        prefix, rest = mb.group(1), mb.group(2)
        m_bold = re.match(r"^(\*\*[^*]+:\*\*)(\s*\{\{[^{}]+\}\})$", rest)
        if m_bold:
            return ("bullet", prefix, m_bold.group(1), m_bold.group(2))
        m_plain = re.match(r"^([A-Za-z][^:{*|]*:)(\s*\{\{[^{}]+\}\})$", rest)
        if m_plain:
            return ("bullet", prefix, m_plain.group(1), m_plain.group(2))
        if prefix.endswith("[ ] ") and "{{" not in rest and "**" not in rest and re.search(r"[A-Za-z]{2,}", rest):
            return ("bullet", prefix, rest, "")
        bare = re.sub(r"`[^`]*`|\{\{[^{}]*\}\}", "", rest)
        if re.search(r"[A-Za-z]{2,}", bare):
            return ("whole", stripped)
        return None
    bare = re.sub(r"`[^`]*`|\{\{[^{}]*\}\}", "", re.sub(r"^\d+\.\s*", "", stripped))
    if re.search(r"[A-Za-z]{2,}", bare):
        return ("whole", stripped)
    return None


def template_english_keys(text: str) -> tuple[set[str], set[str]]:
    """(heading_keys, other_keys) extracted from a template's front matter and body (excluding comments and code fences)."""
    headings, other = set(), set()
    fm, body = split_front_matter(text)
    fm = fm or {}
    if isinstance(fm.get("title"), str) and fm["title"].strip():
        other.add(fm["title"].strip())
    for c in fm.get("checks") or []:
        if isinstance(c, dict):
            for k in ("section", "rows_in", "headings_in", "listed_in", "sections_in"):
                if isinstance(c.get(k), str):
                    headings.add(c[k])
            for col in c.get("columns") or []:
                if isinstance(col, str):
                    other.add(col)
    clean = re.sub(r"<!--.*?-->", "", _TPL_FENCE.sub("", body), flags=re.S)
    lines = clean.splitlines()
    in_table = False
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            in_table = False
            h = re.sub(r"\s+#+\s*$", "", m.group(2))
            if not _is_pure_slot(h):
                (headings if len(m.group(1)) >= 2 else other).add(h)
        elif i + 1 < len(lines) and line.lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            in_table = True
            s = line.strip()[1:]
            if s.endswith("|") and not s.endswith("\\|"):
                s = s[:-1]
            for col in (c.strip() for c in re.split(r"(?<!\\)\|", s)):
                if col and not _is_pure_slot(col):
                    other.add(col)
        elif in_table and line.lstrip().startswith("|"):
            if not re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
                s = line.strip()[1:]
                if s.endswith("|") and not s.endswith("\\|"):
                    s = s[:-1]
                for cell in (c.strip() for c in re.split(r"(?<!\\)\|", s)):
                    if cell and "{{" not in cell:
                        other.add(cell)
        else:
            in_table = False
            tk = _template_line_key(line)
            if tk:
                other.add(tk[1] if tk[0] == "whole" else tk[2])
    return headings, other


def known_english_keys() -> tuple[set[str], set[str]]:
    """(all_keys, heading_keys) across every shipped default template and CODE_STRINGS."""
    all_keys, heading_keys = set(CODE_STRINGS), set()
    registers = default_config()["registers"]
    all_keys.update(f for r in registers.values() for f in r["fields"])
    tpl_dir = SKILL / "assets" / "templates"
    if tpl_dir.is_dir():
        for p in sorted(tpl_dir.glob("*.md")):
            h, o = template_english_keys(read(p))
            heading_keys |= h
            all_keys |= h | o
    return all_keys, heading_keys


class I18n:
    """Loaded strings, meta defaults and enum display names for one language."""

    def __init__(self, lang: str, meta: dict, strings: dict, enums: dict, *,
                 has_file: bool = True, project_strings: dict | None = None, project_strings_path: str | None = None):
        self.lang = lang
        self.english = is_english(lang)
        self.meta = dict(meta)
        self.strings = dict(strings)
        self.enums = {k: dict(v) for k, v in enums.items()}
        self.has_file = has_file
        self.complete = bool(self.meta.get("complete", True))
        self.decimal = self.meta.get("decimal") if isinstance(self.meta.get("decimal"), str) and len(self.meta.get("decimal")) == 1 else None
        digs = self.meta.get("digits")
        self._digit_map = {ord("0") + i: ch for i, ch in enumerate(digs)} if isinstance(digs, str) and len(digs) == 10 else None
        self.missing_keys: list[str] = []
        self.project_strings = dict(project_strings or {})
        self.project_strings_path = project_strings_path

    def t(self, key: str, **kwargs) -> str:
        if self.english:
            text = key
        elif key in self.strings:
            text = self.strings[key]
        else:
            text = key
            if key not in self.missing_keys:
                self.missing_keys.append(key)
        return text.format(**kwargs) if kwargs else text

    def enum(self, vocab_name: str, value, default: str | None = None) -> str:
        if value is None or value == "":
            return self.t(default) if default is not None else ""
        s = str(value)
        if self.english:
            return s
        return self.enums.get(vocab_name, {}).get(s, s)

    def digits(self, text) -> str:
        s = str(text)
        return s.translate(self._digit_map) if self._digit_map else s

    def num(self, value) -> str:
        return self.digits(value)

    def fmt_amount(self, value) -> str:
        return fmt_amount(value, i18n=self)

    def fallback_notice(self) -> str | None:
        if not self.has_file:
            return f"note: no strings file for language `{self.lang}`; written in English"
        if self.english or self.complete or not self.missing_keys:
            return None
        shown = ", ".join(self.missing_keys[:20])
        more = f" (+{len(self.missing_keys) - 20} more)" if len(self.missing_keys) > 20 else ""
        return f"note: language `{self.lang}` is partial; fell back to English for: {shown}{more}"


def load_i18n(root, cfg, lang: str | None = None, *, strict: bool = True, fallback: bool = False) -> I18n:
    """Load shipped + project strings for lang (default: draft language). A non-English language with no strings file raises MissingStringsError when strict, and reads as English when fallback (or not strict)."""
    code = lang or languages(cfg)["draft"]
    block = cfg.get("languages") if isinstance(cfg, dict) else None
    raw = block.get(code) if isinstance(block, dict) else None
    cfg_lang_block = copy.deepcopy(raw) if isinstance(raw, dict) else {}  # not languages()["info"]: that already holds the shipped meta

    if is_english(code):
        return I18n(code, cfg_lang_block, {}, {}, has_file=True)

    meta, strings, enums = {}, {}, {}
    found_any = False

    for p in shipped_i18n_paths(code):
        found_any = True
        data = _load_i18n_file(p)
        if isinstance(data.get("meta"), dict):
            meta.update(data["meta"])
        if isinstance(data.get("strings"), dict):
            for k, v in data["strings"].items():
                if isinstance(k, str) and isinstance(v, str) and v:  # "" is not translated yet
                    strings[k] = v
        if isinstance(data.get("enums"), dict):
            for vk, vm in data["enums"].items():
                if isinstance(vm, dict):
                    enums.setdefault(vk, {}).update({str(ek): str(ev) for ek, ev in vm.items()})

    project_strings = {}
    project_strings_path = None
    rel_strings = cfg_lang_block.get("strings")
    if not rel_strings and "-" in code and isinstance(cfg, dict) and isinstance(cfg.get("languages"), dict):
        base_block = cfg["languages"].get(code.split("-")[0])
        if isinstance(base_block, dict):
            rel_strings = base_block.get("strings")

    if isinstance(rel_strings, str) and rel_strings.strip() and root is not None:
        if outside(root, rel_strings):
            raise ValueError(f"languages.{code}.strings `{rel_strings}` must stay inside the project")
        p_path = Path(root) / rel_strings
        if not p_path.is_file():
            if strict:
                raise MissingStringsError(f"strings file `{rel_strings}` not found for language `{code}`")
        else:
            found_any = True
            project_strings_path = rel_strings
            pdata = _load_i18n_file(p_path)
            if isinstance(pdata.get("meta"), dict):
                meta.update(pdata["meta"])
            if isinstance(pdata.get("strings"), dict):
                for k, v in pdata["strings"].items():
                    if isinstance(k, str) and isinstance(v, str) and v:
                        strings[k] = v
                        project_strings[k] = v
            if isinstance(pdata.get("enums"), dict):
                for vk, vm in pdata["enums"].items():
                    if isinstance(vm, dict):
                        enums.setdefault(vk, {}).update({str(ek): str(ev) for ek, ev in vm.items()})

    if not found_any and strict and not fallback:
        raise MissingStringsError(
            f"no strings file found for language `{code}`; set `languages.{code}.strings` in pmo/config.yaml to a YAML file in your project, set `generator: null` and add a translated template under pmo/templates/, or open an issue on the pmo-docs repo to add `{code}`"
        )

    if not found_any:  # shortcut: v1.x keeps English views and reports here; v2.0 stops instead
        english = I18n(code, {}, {}, {}, has_file=False)
        english.english = True
        return english

    meta.update(cfg_lang_block)
    return I18n(code, meta, strings, enums, has_file=found_any,
                project_strings=project_strings, project_strings_path=project_strings_path)


def unused_project_strings(root, cfg) -> list[tuple[str, list[str]]]:
    """[(rel_path, [unused_keys])] for every project strings file configured under cfg['languages']."""
    langs = cfg.get("languages") if isinstance(cfg, dict) else None
    if not isinstance(langs, dict) or root is None:
        return []
    known, _ = known_english_keys()
    out = []
    seen_paths = set()
    for code, block in langs.items():
        if code in ("draft", "translations") or not isinstance(block, dict):
            continue
        rel = block.get("strings")
        if not isinstance(rel, str) or not rel.strip() or rel in seen_paths:
            continue
        if outside(root, rel):
            continue
        p = Path(root) / rel
        if not p.is_file():
            continue
        seen_paths.add(rel)
        try:
            pdata = _load_i18n_file(p)
        except (yaml.YAMLError, ValueError, UnicodeDecodeError):
            continue
        pstrings = pdata.get("strings")
        if isinstance(pstrings, dict):
            unused = sorted(k for k in pstrings if isinstance(k, str) and k not in known)
            if unused:
                out.append((rel, unused))
    return out


def _localize_front_matter(fm_text: str, i18n: I18n) -> str:
    """Localize title: and checks: section/column names in template front matter while preserving YAML layout."""
    fm = yaml.safe_load(fm_text) or {}
    if not isinstance(fm, dict):
        return fm_text
    lines = fm_text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m_title = re.match(r'^title:\s*"(.*)"\s*$', line)
        if m_title and m_title.group(1) in i18n.strings:
            tr = i18n.t(m_title.group(1)).replace("\\", "\\\\").replace('"', '\\"')
            out.append(f'title: "{tr}"')
            i += 1
            continue
        if line.strip() == "checks:" and isinstance(fm.get("checks"), list):
            # Rewrite checks block with localized section and column names
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t", "-"))):
                i += 1
            new_checks = []
            for c in fm["checks"]:
                if isinstance(c, dict):
                    nc = dict(c)
                    for k in ("section", "rows_in", "headings_in", "listed_in", "sections_in"):
                        if isinstance(nc.get(k), str):
                            nc[k] = i18n.t(nc[k])
                    if isinstance(nc.get("columns"), list):
                        nc["columns"] = [i18n.t(col) if isinstance(col, str) else col for col in nc["columns"]]
                    new_checks.append(nc)
                else:
                    new_checks.append(c)
            dumped = yaml.safe_dump({"checks": new_checks}, allow_unicode=True, sort_keys=False).rstrip("\n")
            out.extend(dumped.splitlines())
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def localize_template(cfg, doc_type: str, lang: str, *, root=None, i18n: I18n | None = None) -> str:
    """Map a default template's headings, table columns, label lines and checks: section/column names through the strings file; comments stay as written."""
    dt = _doc_type(cfg, doc_type) or {}
    tpl_name = dt.get("template", f"{doc_type}.md")
    tpl_path = SKILL / "assets" / "templates" / tpl_name
    text = read(tpl_path)
    if is_english(lang):
        return text
    if i18n is None:
        i18n = load_i18n(root, cfg, lang)
    m = FRONT_MATTER.match(text)
    if m:
        fm_text = _localize_front_matter(m.group(1) or "", i18n)
        body = text[m.end():]
    else:
        fm_text = None
        body = text

    lines = body.splitlines()
    out = []
    in_fence = None
    in_comment = False
    in_table = False
    i = 0
    while i < len(lines):
        line = lines[i]
        # Track HTML comments (keep verbatim)
        if in_comment:
            out.append(line)
            if "-->" in line:
                in_comment = False
            i += 1
            continue
        if line.lstrip().startswith("<!--"):
            in_table = False
            out.append(line)
            if "-->" not in line:
                in_comment = True
            i += 1
            continue
        # Track fenced code blocks (keep verbatim)
        fm_fence = re.match(r"^ {0,3}(```|~~~)", line)
        if fm_fence:
            in_table = False
            marker = fm_fence.group(1)
            if in_fence is None:
                in_fence = marker
            elif in_fence == marker:
                in_fence = None
            out.append(line)
            i += 1
            continue
        if in_fence is not None:
            out.append(line)
            i += 1
            continue

        # Headings
        mh = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if mh:
            in_table = False
            hashes, title = mh.group(1), re.sub(r"\s+#+\s*$", "", mh.group(2))
            if not _is_pure_slot(title):
                out.append(f"{hashes} {i18n.t(title)}")
            else:
                out.append(line)
            i += 1
            continue

        # Table header row (followed by |---| separator)
        if i + 1 < len(lines) and line.lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            in_table = True
            s = line.strip()[1:]
            if s.endswith("|") and not s.endswith("\\|"):
                s = s[:-1]
            cols = [c.strip() for c in re.split(r"(?<!\\)\|", s)]
            new_cols = [c if _is_pure_slot(c) else i18n.t(c) for c in cols]
            out.append("| " + " | ".join(new_cols) + " |")
            i += 1
            continue

        # Table body rows (localize fixed non-placeholder cell labels)
        if in_table and line.lstrip().startswith("|"):
            if re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
                out.append(line)
            else:
                s = line.strip()[1:]
                if s.endswith("|") and not s.endswith("\\|"):
                    s = s[:-1]
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", s)]
                new_cells = [i18n.t(c) if (c and "{{" not in c) else c for c in cells]
                out.append("| " + " | ".join(new_cells) + " |")
            i += 1
            continue
        in_table = False

        # Bullet labels, checklists, label lines and fixed prose lines
        tk = _template_line_key(line)
        if tk:
            if tk[0] == "bullet":
                out.append(tk[1] + i18n.t(tk[2]) + tk[3])
            else:
                out.append(i18n.t(tk[1]))
            i += 1
            continue

        out.append(line)
        i += 1

    new_body = "\n".join(out) + ("\n" if body.endswith("\n") else "")
    if fm_text is not None:
        return f"---\n{fm_text}\n---\n{new_body}"
    return new_body


def run(main):
    """Run a script's main(). An unexpected error prints one line and exits 2: 1 means findings."""
    try:
        return main()
    except Exception as e:
        if os.environ.get("PMO_DEBUG"):
            raise
        print(f"ERROR {Path(sys.argv[0]).name}: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
