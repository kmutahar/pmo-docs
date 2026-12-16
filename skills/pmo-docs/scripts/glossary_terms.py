#!/usr/bin/env python3
"""List repeated domain terms in a draft that are missing from a language's glossary.

Usage:
    python3 glossary_terms.py FILE --lang CODE [--min-count N] [--project DIR]

Strictly read-only: reads FILE (in the draft language), the target language's glossary
(`languages.<lang>.glossary` when configured), and the strings files of the draft and
target languages. Writes nothing.

Text inside front matter, HTML comments and fenced code blocks is skipped, as are URLs and
register ids. Words are Unicode \\w+ runs, NFC-normalised and casefolded, without Arabic
vowel marks. A run stops at punctuation, a blank line, a heading, a list item or a table
cell, not at a wrapped line, emphasis, a hyphen or an apostrophe. Candidates are 1- to 3-word runs that
neither start nor end with a stopword and contain no digit-only word, occurring at least
`--min-count` times (default 3). Terms already in the glossary (`Approved`, `Proposed`,
or `Do not translate`), terms covered by either language's strings file, and stopwords
are skipped. Output is `count<TAB>term`, sorted by count descending then term.

Exit codes: 0 ok, 2 usage error, missing/unreadable file, path outside the project,
or a config the skill refuses.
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
CHUNK_SPLIT_RE = re.compile(r"[^\w\s'’-]+")
# Arabic vowel marks and tatweel: \w does not match the marks, so they would cut a word apart
ARABIC_MARKS_RE = re.compile("[\u0640\u064b-\u065f\u0670\u06d6-\u06ed]")
NOISE_RE = re.compile(r"\]\([^)\n]*\)|https?://\S+|\b[A-Z]+-\d+\b")  # link targets, URLs, register ids
HEADING_RE = re.compile(r"(?m)^[ \t]*#.*$")
BLOCK_BREAK_RE = re.compile(r"\n(?=[ \t]*(?:\n|[-*+>|]\s|\d+[.)]\s))|\s[-–—]+\s")
EMPHASIS_RE = re.compile(r"[*`~\[\]]+|(?<!\w)_+|_+(?!\w)")
POSSESSIVE_RE = re.compile(r"['’]s\b")


def _fold(text: str) -> str:
    """NFC, casefold, drop Arabic marks and possessive 's."""
    folded = ARABIC_MARKS_RE.sub("", unicodedata.normalize("NFC", text)).casefold()
    return POSSESSIVE_RE.sub("", folded)


def _norm_words(text: str) -> list[str]:
    """NFC-normalised, casefolded Unicode \\w+ words from text."""
    return [w for w in WORD_RE.findall(_fold(text)) if any(ch.isalnum() for ch in w)]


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


def load_glossary_terms(root: Path, cfg: dict, lang: str) -> set[str]:
    """Normalised terms already in Approved, Proposed, or Do not translate of lang's glossary."""
    rel = pc.glossary_path(cfg, lang)
    if not rel or pc.outside(root, rel):
        return set()
    path = root / rel
    if not path.is_file():
        return set()
    text = pc.read(path)  # unreadable: pc.run exits 2, rather than report known terms as missing

    terms: set[str] = set()
    for lv, title, body in sc.sections(text):
        if lv != 2:
            continue
        heading = title.strip()
        if heading in ("Approved", "Proposed"):
            for headers, rows in sc.tables(body):
                term_idx = 1
                for i, h in enumerate(headers):
                    if h.strip().casefold() == "term":
                        term_idx = i
                        break
                for row in rows:
                    if term_idx < len(row):
                        t = _norm_term(row[term_idx])
                        if t:
                            terms.add(t)
        elif heading == "Do not translate":
            for line in body.splitlines():
                m = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
                if m:
                    t = _norm_term(m.group(1))
                    if t:
                        terms.add(t)
    return terms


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
    for chunk in CHUNK_SPLIT_RE.split(body):
        words = [w for w in WORD_RE.findall(chunk) if any(ch.isalnum() for ch in w)]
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
    ap.add_argument("file", help="draft Markdown file in the project's draft language")
    ap.add_argument("--lang", required=True, metavar="CODE", help="target language code whose glossary is read")
    ap.add_argument("--min-count", type=int, default=3, metavar="N", help="minimum occurrences to report (default: 3)")
    pc.add_project_arg(ap)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.min_count < 1:
        ap.error("--min-count must be at least 1")

    root = Path(a.project).resolve()
    if not root.is_dir():
        ap.error(f"project folder not found: {a.project}")

    cfg = pc.load_config(root)
    if bad := render_views.config_errors(cfg, root=root):
        print("\n".join("ERROR " + e for e in bad), file=sys.stderr)
        return 2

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

    skip_terms = load_glossary_terms(root, cfg, a.lang) | load_strings_terms(root, cfg, (draft_lang, a.lang))
    for cnt, term in extract_terms(text, stopwords=stopwords, skip_terms=skip_terms, min_count=a.min_count):
        print(f"{cnt}\t{term}")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
