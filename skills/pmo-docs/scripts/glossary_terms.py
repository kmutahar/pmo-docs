#!/usr/bin/env python3
"""List missing domain terms in a draft, or check, number and group a language's glossary.

Usage:
    python3 glossary_terms.py FILE --lang CODE [--min-count N] [--project DIR]
    python3 glossary_terms.py --lang CODE (--check | --next-id | --group) [--project DIR]

Strictly read-only: reads FILE (in the draft language), the target language's glossary
(`languages.<lang>.glossary` when configured), the roster (`slug` and full name skipped as
noise), and the strings files of the draft and target languages. Writes nothing.

With FILE: text inside front matter, HTML comments and fenced code blocks is skipped, as are
URLs and register ids. Words are Unicode alphanumeric runs plus combining marks (`Mn`/`Mc`),
NFC-normalised and casefolded, without Arabic vowel marks. A run stops at punctuation, a blank
line, a heading, a list item or a table cell, not at a wrapped line, emphasis, a hyphen or an
apostrophe. Candidates are 1- to 3-word runs that neither start nor end with a stopword and
contain no digit-only word, occurring at least `--min-count` times (default 3). Terms already
in the glossary (`Approved`, `Proposed`, or `Do not translate`), terms covered by either
language's strings file, roster slugs/names, and stopwords are skipped. Output is
`count<TAB>term`, sorted by count descending then term.

Glossary helper modes (no FILE; may be combined):
    --check    flag malformed or missing IDs, duplicate IDs, duplicate terms (same normalised
               term and translation), conflicting terms (same term, different translations),
               and terms also listed under `## Do not translate`. Exits 1 when findings appear.
    --next-id  print the next free `G-nnn` ID (`next_id: G-NNN`) and suggested IDs for any
               unnumbered rows (`unnumbered: ...`).
    --group    print `## Approved` rows grouped by `Note` and `## Proposed` rows grouped by
               `Seen in` (`(none)` when blank).

Exit codes: 0 ok, 1 findings printed by --check, 2 usage error, missing/unreadable file,
missing/unconfigured glossary in helper modes, path outside the project, or a config the skill refuses.
"""
import argparse
from collections import Counter
import re
import sys
import unicodedata
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402
import structure_check as sc  # noqa: E402

STOPWORDS_DIR = pc.SKILL / "assets" / "i18n" / "stopwords"
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
PLACEHOLDER_RE = re.compile(r"\{\{?[^{}]+\}\}?")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
WORD_RE = re.compile(r"\w+")
# Arabic vowel marks and tatweel: optional diacritics stripped so marked/unmarked words match
ARABIC_MARKS_RE = re.compile("[\u0640\u064b-\u065f\u0670\u06d6-\u06ed]")
NOISE_RE = re.compile(r"\]\([^)\n]*\)|https?://\S+|\b[A-Z]+-\d+\b")  # link targets, URLs, register ids
HEADING_RE = re.compile(r"(?m)^[ \t]*#.*$")
BLOCK_BREAK_RE = re.compile(r"\n(?=[ \t]*(?:\n|[-*+>|]\s|\d+[.)]\s))|\s[-–—]+\s")
EMPHASIS_RE = re.compile(r"[*`~\[\]]+|(?<!\w)_+|_+(?!\w)")
POSSESSIVE_RE = re.compile(r"['’]s\b")
GLOSSARY_ID_RE = re.compile(r"G-([0-9]{3,})")
CHUNK_KEEP_CHARS = set(" \t\r\n'’-")


def _is_word_char(ch: str) -> bool:
    """True for letters/digits, underscore, and non-spacing/spacing combining marks (e.g. Indic matras)."""
    return ch.isalnum() or ch == "_" or unicodedata.category(ch) in ("Mn", "Mc")


def _split_chunks(text: str) -> list[str]:
    """Split text at punctuation/symbols while keeping spaces, hyphens, apostrophes and combining marks."""
    chunks: list[str] = []
    start = 0
    for i, ch in enumerate(text):
        if not (_is_word_char(ch) or ch in CHUNK_KEEP_CHARS):
            if i > start:
                chunks.append(text[start:i])
            start = i + 1
    if start < len(text):
        chunks.append(text[start:])
    return chunks


def _extract_words(text: str) -> list[str]:
    """Extract runs of word chars (including combining marks) containing at least one alphanumeric char."""
    words: list[str] = []
    cur: list[str] = []
    for ch in text:
        if _is_word_char(ch):
            cur.append(ch)
        elif cur:
            w = "".join(cur)
            if any(c.isalnum() for c in w):
                words.append(w)
            cur = []
    if cur:
        w = "".join(cur)
        if any(c.isalnum() for c in w):
            words.append(w)
    return words


def _fold(text: str) -> str:
    """NFC, drop Arabic vowel marks/tatweel, casefold, drop possessive 's."""
    folded = ARABIC_MARKS_RE.sub("", unicodedata.normalize("NFC", text)).casefold()
    return POSSESSIVE_RE.sub("", folded)


def _norm_words(text: str) -> list[str]:
    """NFC-normalised, casefolded words (preserving non-Arabic combining marks) from text."""
    return _extract_words(_fold(text))


def _norm_term(text: str) -> str:
    """Canonical space-joined form of a term for matching."""
    return " ".join(_norm_words(text))


def load_stopwords(lang: str) -> tuple[set[str], bool]:
    """(stopwords, found) for lang, falling back from <lang>-<region> to <lang>."""
    code = (lang or "en").strip().lower()
    candidates = [code]
    if "-" in code:
        candidates.append(code.split("-", 1)[0])
    for name in candidates:
        p = STOPWORDS_DIR / f"{name}.txt"
        if p.is_file():
            words = set()
            for raw in pc.read(p).splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                words.add(_fold(line))
            return words, True
    return set(), False


def parse_glossary(text: str) -> dict:
    """Parse a glossary Markdown file into approved/proposed row dicts and do-not-translate terms."""
    data = {"approved": [], "proposed": [], "dnt": []}
    for lv, title, body in sc.sections(text):
        if lv != 2:
            continue
        heading = title.strip()
        if heading in ("Approved", "Proposed"):
            key = heading.lower()
            for headers, rows in sc.tables(body):
                cols = {h.strip().casefold(): i for i, h in enumerate(headers)}
                id_idx = cols.get("id", 0)
                term_idx = cols.get("term", 1)
                trans_idx = cols.get("translation", 2)
                meta_idx = cols.get("note", 3) if key == "approved" else cols.get("seen in", 3)
                date_idx = cols.get("date", 4) if key == "proposed" else None
                for row in rows:
                    def cell(idx):
                        return row[idx].strip() if idx is not None and idx < len(row) else ""
                    data[key].append({
                        "section": heading,
                        "id": cell(id_idx),
                        "term": cell(term_idx),
                        "translation": cell(trans_idx),
                        "meta": cell(meta_idx),
                        "date": cell(date_idx),
                    })
        elif heading == "Do not translate":
            for line in body.splitlines():
                m = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
                if m:
                    data["dnt"].append(m.group(1).strip())
    return data


def _glossary_file(root: Path, cfg: dict, lang: str) -> Path | None:
    rel = pc.glossary_path(cfg, lang)
    if not rel or pc.outside(root, rel):
        return None
    path = root / rel
    return path if path.is_file() else None


def load_glossary_terms(root: Path, cfg: dict, lang: str) -> set[str]:
    """Normalised terms already in Approved, Proposed, or Do not translate of lang's glossary."""
    path = _glossary_file(root, cfg, lang)
    if path is None:
        return set()
    data = parse_glossary(pc.read(path))  # unreadable: pc.run exits 2, rather than report known terms as missing
    terms: set[str] = set()
    for row in data["approved"] + data["proposed"]:
        t = _norm_term(row["term"])
        if t:
            terms.add(t)
    for item in data["dnt"]:
        t = _norm_term(item)
        if t:
            terms.add(t)
    return terms


def load_roster_terms(root: Path, cfg: dict) -> set[str]:
    """Normalised roster slugs and full names to exclude from candidate noise."""
    terms: set[str] = set()
    for slug, name in pc.roster_names(root, cfg).items():
        for raw in (slug, name):
            t = _norm_term(raw)
            if t:
                terms.add(t)
    return terms


def next_id_number(data: dict) -> int:
    """Next free numeric G-nnn ID (one above the highest valid ID, minimum 1)."""
    highest = 0
    for row in data["approved"] + data["proposed"]:
        m = GLOSSARY_ID_RE.fullmatch(row["id"])
        if m:
            highest = max(highest, int(m.group(1)))
    return highest + 1


def format_next_id(data: dict) -> str:
    """Format the next free G-nnn ID and suggested assignments for unnumbered rows."""
    nxt = next_id_number(data)
    lines = [f"next_id: G-{nxt:03d}"]
    for row in data["approved"] + data["proposed"]:
        if not row["id"] and (row["term"] or row["translation"]):
            lines.append(f"unnumbered: {row['term']} -> {row['translation']} (assign G-{nxt:03d})")
            nxt += 1
    return "\n".join(lines)


def check_glossary(data: dict) -> list[str]:
    """Return findings for missing/malformed/duplicate IDs, duplicate/conflicting terms and DNT overlaps."""
    findings: list[str] = []
    seen_ids: dict[str, str] = {}
    by_term: dict[str, list[tuple[str, str, str]]] = {}
    dnt_terms = {_norm_term(item) for item in data["dnt"] if _norm_term(item)}

    for row in data["approved"] + data["proposed"]:
        gid = row["id"]
        label = gid or row["term"] or row["section"]
        if not gid:
            findings.append(f"MISSING_ID: {row['section']} row `{row['term']}` has no ID")
        elif not GLOSSARY_ID_RE.fullmatch(gid):
            findings.append(f"BAD_ID: {row['section']} row `{gid}` is not an ID like G-001")
        elif gid in seen_ids:
            findings.append(f"DUPLICATE_ID: {gid} appears in {seen_ids[gid]} and {row['section']}")
        else:
            seen_ids[gid] = row["section"]

        nterm = _norm_term(row["term"])
        if not nterm:
            continue
        if nterm in dnt_terms:
            findings.append(f"DNT_OVERLAP: `{row['term']}` ({label}) is also under Do not translate")
        by_term.setdefault(nterm, []).append((label, row["term"], row["translation"]))

    for nterm, entries in sorted(by_term.items()):
        if len(entries) < 2:
            continue
        norms = {_norm_term(trans) for _, _, trans in entries}
        summary = ", ".join(f'"{trans}" ({lbl})' for lbl, _, trans in entries)
        if len(norms) > 1:
            findings.append(f'CONFLICT: "{nterm}" -> {summary}')
        else:
            findings.append(f'DUPLICATE_TERM: "{nterm}" -> {summary}')
    return findings


def group_glossary(data: dict) -> str:
    """Render Approved rows grouped by Note and Proposed rows grouped by Seen in."""
    out: list[str] = []
    for key, heading in (("approved", "Approved"), ("proposed", "Proposed")):
        out.append(f"## {heading}")
        groups: dict[str, list[dict]] = {}
        for row in data[key]:
            topic = row["meta"].strip() or "(none)"
            groups.setdefault(topic, []).append(row)
        if not groups:
            out.append("- None")
        else:
            for topic in sorted(groups):
                out.append(f"### {topic}")
                for row in groups[topic]:
                    gid = row["id"] or "(no ID)"
                    out.append(f"- `{gid}` {row['term']} -> {row['translation']}")
        out.append("")
    return "\n".join(out).rstrip()


def _collect_string_terms(text: str, out: set[str]) -> None:
    """Add normalised string text and any **label:** spans inside it (placeholders stripped)."""
    cleaned = PLACEHOLDER_RE.sub(" ", text)
    full = _norm_term(cleaned)
    if full:
        out.add(full)
    for m in BOLD_RE.finditer(cleaned):
        lbl = _norm_term(m.group(1))
        if lbl:
            out.add(lbl)


def load_strings_terms(root: Path, cfg: dict, langs: tuple[str, ...]) -> set[str]:
    """Normalised terms covered by the strings files (and enums) of any of langs."""
    terms: set[str] = set()
    seen: set[str] = set()
    for lang in langs:
        if not lang or lang in seen:
            continue
        seen.add(lang)
        i18n = pc.load_i18n(root, cfg, lang, strict=False)
        for k, v in i18n.strings.items():
            _collect_string_terms(k, terms)
            _collect_string_terms(v, terms)
        for vm in i18n.enums.values():
            for ek, ev in vm.items():
                _collect_string_terms(ek, terms)
                _collect_string_terms(ev, terms)
    return terms


def strip_non_body(text: str) -> str:
    """Return document text outside front matter, fenced code blocks and HTML comments."""
    _, body = pc.split_front_matter(text)
    body = sc.strip_fences(body)
    return COMMENT_RE.sub("", body)


def extract_terms(
    text: str,
    *,
    stopwords: set[str],
    skip_terms: set[str],
    min_count: int = 3,
) -> list[tuple[int, str]]:
    """Return [(count, term)] sorted by (-count, term)."""
    body = NOISE_RE.sub(" . ", strip_non_body(text))
    body = HEADING_RE.sub(lambda m: m.group(0) + " .\n", body)
    body = BLOCK_BREAK_RE.sub(" . ", body)
    body = _fold(EMPHASIS_RE.sub("", body))
    counts: Counter[str] = Counter()
    for chunk in _split_chunks(body):
        words = _extract_words(chunk)
        n_words = len(words)
        for i in range(n_words):
            if words[i] in stopwords or words[i].isdigit():
                continue
            for length in (1, 2, 3):
                j = i + length
                if j > n_words:
                    break
                gram = words[i:j]
                if gram[-1] in stopwords or any(w.isdigit() for w in gram):
                    continue
                term = " ".join(gram)
                if term in skip_terms:
                    continue
                counts[term] += 1
    results = [(cnt, term) for term, cnt in counts.items() if cnt >= min_count]
    results.sort(key=lambda item: (-item[0], item[1]))
    return results


def _resolve_file(root: Path, file_arg: str) -> Path:
    p = Path(file_arg)
    if p.is_absolute():
        return p.resolve()
    cand = root / p
    if cand.exists() or not p.exists():
        return cand.resolve()
    return p.resolve()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="draft Markdown file in the project's draft language (omit with --check/--next-id/--group)")
    ap.add_argument("--lang", required=True, metavar="CODE", help="target language code whose glossary is read")
    ap.add_argument("--min-count", type=int, default=3, metavar="N", help="minimum occurrences to report (default: 3)")
    ap.add_argument("--check", action="store_true", help="check the glossary for missing/bad/duplicate IDs, duplicate or conflicting terms, and DNT overlaps")
    ap.add_argument("--next-id", action="store_true", help="print the next free G-nnn ID and suggested IDs for unnumbered rows")
    ap.add_argument("--group", action="store_true", help="group Approved rows by Note and Proposed rows by Seen in")
    pc.add_project_arg(ap)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.min_count < 1:
        ap.error("--min-count must be at least 1")

    helper_mode = a.check or a.next_id or a.group
    if helper_mode and a.file:
        ap.error("FILE cannot be combined with --check, --next-id or --group")
    if not helper_mode and not a.file:
        ap.error("FILE is required (or pass --check, --next-id or --group)")

    root = Path(a.project).resolve()
    if not root.is_dir():
        ap.error(f"project folder not found: {a.project}")

    cfg = pc.load_config(root)
    if bad := render_views.config_errors(cfg, root=root):
        print("\n".join("ERROR " + e for e in bad), file=sys.stderr)
        return 2

    if helper_mode:
        gpath = _glossary_file(root, cfg, a.lang)
        if gpath is None:
            print(f"ERROR no glossary file found for language `{a.lang}`", file=sys.stderr)
            return 2
        try:
            data = parse_glossary(pc.read(gpath))
        except (UnicodeDecodeError, OSError) as e:
            print(f"ERROR {gpath.name}: cannot read as UTF-8 ({e})", file=sys.stderr)
            return 2
        blocks: list[str] = []
        exit_code = 0
        if a.next_id:
            blocks.append(format_next_id(data))
        if a.check:
            findings = check_glossary(data)
            if findings:
                blocks.append("\n".join(findings))
                exit_code = 1
            else:
                blocks.append("glossary ok: no ID or term issues found")
        if a.group:
            blocks.append(group_glossary(data))
        print("\n\n".join(blocks))
        return exit_code

    target = _resolve_file(root, a.file)
    if pc.outside(root, target):
        print(f"ERROR {a.file}: file must stay inside the project", file=sys.stderr)
        return 2
    if not target.is_file():
        print(f"ERROR {a.file}: file not found", file=sys.stderr)
        return 2
    try:
        text = pc.read(target)
    except (UnicodeDecodeError, OSError) as e:
        print(f"ERROR {a.file}: cannot read as UTF-8 ({e})", file=sys.stderr)
        return 2

    draft_lang = pc.languages(cfg)["draft"]
    stopwords, found_sw = load_stopwords(draft_lang)
    if not found_sw:
        print(f"note: no stopword list for language `{draft_lang}`; counting all words", file=sys.stderr)

    skip_terms = (
        load_glossary_terms(root, cfg, a.lang)
        | load_strings_terms(root, cfg, (draft_lang, a.lang))
        | load_roster_terms(root, cfg)
    )
    for cnt, term in extract_terms(text, stopwords=stopwords, skip_terms=skip_terms, min_count=a.min_count):
        print(f"{cnt}\t{term}")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
