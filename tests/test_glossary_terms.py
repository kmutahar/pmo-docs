"""Tests for scripts/glossary_terms.py on a temp copy of tests/fixtures/acme. Run: python3 -m unittest tests.test_glossary_terms"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def run_tool(project, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / "glossary_terms.py"), *args, "--project", str(project)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class GlossaryTerms(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)

    def _write_doc(self, name: str, text: str) -> Path:
        p = self.root / "pmo/documents" / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_help(self):
        code, out, err = run_tool(self.root, "--help")
        self.assertEqual(code, 0, err)
        self.assertIn("--lang", out)
        self.assertIn("--min-count", out)

    def test_deterministic_english_and_skips_glossary_strings_and_non_body(self):
        glossary = self.root / "pmo/data/glossary-ar.md"
        glossary.write_text(
            glossary.read_text(encoding="utf-8")
            + "| G-019 | Checkout flow | تدفق الدفع | doc.md | 2026-03-16 |\n\n"
            + "## Do not translate\n\n"
            + "- Acme Portal\n",
            encoding="utf-8",
        )
        doc = self._write_doc(
            "Draft.md",
            "---\n"
            "title: Frontmatter Repeat Repeat Repeat\n"
            "status: draft\n"
            "---\n\n"
            "# Summary\n\n"
            "<!-- Hidden comment widget widget widget widget -->\n\n"
            "## Open questions\n\n"
            "The payment ledger runs on Acme Portal. The payment ledger uses Checkout flow.\n"
            "Every payment ledger audit checks chain of custody and chain of custody and chain of custody.\n"
            "Status is not recorded. Status is not recorded. Status is not recorded.\n"
            "Decision log and Decision log and Decision log.\n"
            "Checkout flow and Checkout flow and Checkout flow.\n"
            "Acme Portal and Acme Portal and Acme Portal.\n"
            "Numbers 2026 2026 2026 and 42 42 42 are skipped.\n"
            "Caf\u00e9 and Cafe\u0301 and CAF\u00c9 repeat three times.\n\n"
            "```python\n"
            "fenced_only fenced_only fenced_only fenced_only\n"
            "```\n\n"
            "~~~\n"
            "tilde_only tilde_only tilde_only tilde_only\n"
            "~~~\n",
        )
        before = tree(self.root)
        code1, out1, err1 = run_tool(self.root, str(doc.relative_to(self.root)), "--lang", "ar")
        code2, out2, err2 = run_tool(self.root, str(doc.relative_to(self.root)), "--lang", "ar")
        self.assertEqual(code1, 0, err1)
        self.assertEqual(code2, 0, err2)
        self.assertEqual(out1, out2)
        self.assertEqual(err1, "")
        self.assertEqual(tree(self.root), before)

        rows = [line.split("\t") for line in out1.strip().splitlines()]
        terms = {term: int(cnt) for cnt, term in rows}
        # Repeated unknown terms are found (including 3-gram with inner stopword and NFC-normalised café)
        self.assertEqual(terms.get("payment ledger"), 3)
        self.assertEqual(terms.get("chain of custody"), 3)
        self.assertEqual(terms.get("caf\u00e9"), 3)
        # Approved, Proposed, Do not translate are skipped
        self.assertNotIn("decision log", terms)
        self.assertNotIn("checkout flow", terms)
        self.assertNotIn("acme portal", terms)
        # Strings-file words are skipped
        self.assertNotIn("status", terms)
        self.assertNotIn("not recorded", terms)
        self.assertNotIn("open questions", terms)
        # Front matter, comments, fenced blocks and digit-only words are skipped
        self.assertNotIn("repeat", terms)
        self.assertNotIn("widget", terms)
        self.assertNotIn("fenced_only", terms)
        self.assertNotIn("tilde_only", terms)
        self.assertNotIn("2026", terms)
        self.assertNotIn("42", terms)
        # Candidates never start or end with a stopword
        self.assertNotIn("the payment", terms)
        self.assertNotIn("payment ledger runs", terms)
        # Sorted by count desc, then term asc
        expected_order = sorted(rows, key=lambda r: (-int(r[0]), r[1]))
        self.assertEqual(rows, expected_order)

    def test_markdown_layout_does_not_cut_or_invent_terms(self):
        doc = self._write_doc(
            "Layout.md",
            "---\nstatus: draft\n---\n\n"
            "The payment\nledger. A **payment** ledger. The payment-ledger.\n\n"
            "- blue kite\n- red drum\n- blue kite\n- red drum\n- blue kite\n- red drum\n\n"
            "The vendor's portal. The vendor\u2019s portal. The vendor portal. We don't, don't, don't.\n"
            "See DEC-001, DEC-002, DEC-003 at [a](https://example.com) https://example.com/b https://example.com/c\n\n"
            "الحِساب الجاري. الحساب الجاري. الحِسَاب الجاري.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar")
        self.assertEqual(code, 0, err)
        terms = {line.split("\t")[1]: int(line.split("\t")[0]) for line in out.splitlines()}
        for term in ("payment ledger", "blue kite", "vendor portal", "الحساب الجاري"):
            self.assertEqual(terms.get(term), 3, term)
        for term in ("kite red", "s portal", "don", "dec", "https", "com"):
            self.assertNotIn(term, terms)

    def test_unreadable_glossary_exits_2(self):
        (self.root / "pmo/data/glossary-ar.md").write_bytes(b"\xff\xfe")
        doc = self._write_doc("X.md", "---\nstatus: draft\n---\n\nalpha alpha alpha\n")
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar")
        self.assertEqual((code, out), (2, ""), err)

    def test_min_count_flag(self):
        doc = self._write_doc(
            "MinCount.md",
            "---\nstatus: draft\n---\n\n"
            "Alpha beta. Alpha beta. Gamma delta. Gamma delta. Gamma delta. Gamma delta.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar", "--min-count", "4")
        self.assertEqual(code, 0, err)
        terms = {line.split("\t")[1] for line in out.strip().splitlines()}
        self.assertIn("gamma delta", terms)
        self.assertNotIn("alpha beta", terms)

        code2, out2, err2 = run_tool(self.root, str(doc), "--lang", "ar", "--min-count", "2")
        self.assertEqual(code2, 0, err2)
        terms2 = {line.split("\t")[1] for line in out2.strip().splitlines()}
        self.assertIn("alpha beta", terms2)

    def test_arabic_draft_skips_ar_stopwords_and_strings(self):
        cfg = self.root / "pmo/config.yaml"
        text = cfg.read_text(encoding="utf-8")
        text = text.replace(
            "languages:\n  translations: [ar]",
            "languages:\n  draft: ar\n  translations: [en]\n  en: { label: EN, dir: ltr, glossary: pmo/data/glossary-en.md }",
        )
        cfg.write_text(text, encoding="utf-8")
        (self.root / "pmo/data/glossary-en.md").write_text(
            "## Approved\n\n| ID | Term | Translation | Note |\n|---|---|---|---|\n"
            "| G-001 | سجل التدقيق | Audit log | term |\n\n"
            "## Proposed\n\n| ID | Term | Translation | Seen in | Date |\n|---|---|---|---|---|\n",
            encoding="utf-8",
        )
        doc = self._write_doc(
            "ArabicDraft.md",
            "---\nstatus: draft\nlang: ar\ndir: rtl\n---\n\n"
            "## الملخص\n\n"
            "في هذا النظام، تعمل بوابة الدفع مع سجل التدقيق.\n"
            "في كل عملية، تتحقق بوابة الدفع من الحالة وتكتب في سجل التدقيق.\n"
            "الحالة غير مسجل، والحالة غير مسجل، والحالة غير مسجل.\n"
            "تستخدم بوابة الدفع في سجل التدقيق.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "en")
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        terms = {line.split("\t")[1]: int(line.split("\t")[0]) for line in out.strip().splitlines()}
        self.assertEqual(terms.get("بوابة الدفع"), 3)
        # Approved Arabic glossary term skipped
        self.assertNotIn("سجل التدقيق", terms)
        # Arabic strings-file words skipped
        self.assertNotIn("الحالة", terms)
        self.assertNotIn("غير مسجل", terms)
        # Arabic stopwords skipped
        self.assertNotIn("في", terms)
        self.assertNotIn("هذا", terms)

    def test_missing_stopword_list_prints_notice_and_counts_all_words(self):
        cfg = self.root / "pmo/config.yaml"
        text = cfg.read_text(encoding="utf-8")
        text = text.replace("languages:\n", "languages:\n  draft: zz\n  zz: { label: ZZ, dir: ltr }\n")
        cfg.write_text(text, encoding="utf-8")
        doc = self._write_doc(
            "UnknownLang.md",
            "---\nstatus: draft\n---\n\nfoo bar. foo bar. foo bar.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar")
        self.assertEqual(code, 0, err)
        self.assertIn("no stopword list for language `zz`", err)
        terms = {line.split("\t")[1] for line in out.strip().splitlines()}
        self.assertIn("foo bar", terms)

    def test_no_glossary_configured_skips_nothing_from_glossary(self):
        doc = self._write_doc(
            "NoGloss.md",
            "---\nstatus: draft\n---\n\nDecision log. Decision log. Decision log.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "fr")
        self.assertEqual(code, 0, err)
        terms = {line.split("\t")[1] for line in out.strip().splitlines()}
        self.assertIn("decision log", terms)

    def test_refuses_file_outside_project_and_missing_file(self):
        outside = self.tmp / "outside.md"
        outside.write_text("alpha alpha alpha\n", encoding="utf-8")
        code, _, err = run_tool(self.root, str(outside), "--lang", "ar")
        self.assertEqual(code, 2)
        self.assertIn("inside the project", err)

        code2, _, err2 = run_tool(self.root, "pmo/documents/NoSuchFile.md", "--lang", "ar")
        self.assertEqual(code2, 2)
        self.assertIn("not found", err2)

    def test_setup_permissions_includes_glossary_terms(self):
        p = subprocess.run(
            [sys.executable, str(SCRIPTS / "setup.py"), "--project", str(self.root), "--permissions"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("glossary_terms.py *", p.stdout)

    def test_next_id_check_clean_and_group(self):
        before = tree(self.root)
        code, out, err = run_tool(self.root, "--lang", "ar", "--next-id", "--check", "--group")
        self.assertEqual(code, 0, err)
        self.assertEqual(tree(self.root), before)
        self.assertIn("next_id: G-019", out)
        self.assertIn("glossary ok: no ID or term issues found", out)
        self.assertIn("## Approved\n### Decision field label\n", out)
        self.assertIn("- `G-010` Context -> السياق", out)
        self.assertIn("## Proposed\n- None", out)

    def test_check_flags_ids_duplicates_conflicts_and_dnt_overlap(self):
        glossary = self.root / "pmo/data/glossary-ar.md"
        glossary.write_text(
            glossary.read_text(encoding="utf-8")
            + "|  | Audit trail | مسار التدقيق | a.md | 2026-03-16 |\n"
            + "| G-7 | Bad id term | مصطلح | a.md | 2026-03-16 |\n"
            + "| G-018 | Duplicate id | معرف مكرر | b.md | 2026-03-16 |\n"
            + "| G-020 | Context | السياق |  | 2026-03-16 |\n"
            + "| G-021 | Status | الوضع | b.md | 2026-03-16 |\n"
            + "| G-022 | Acme Portal | بوابة أكمي | a.md | 2026-03-16 |\n\n"
            + "## Do not translate\n\n"
            + "- Acme Portal\n",
            encoding="utf-8",
        )
        before = tree(self.root)
        code, out, err = run_tool(self.root, "--lang", "ar", "--check")
        self.assertEqual(code, 1, err)
        self.assertEqual(tree(self.root), before)
        self.assertIn("MISSING_ID: Proposed row `Audit trail` has no ID", out)
        self.assertIn("BAD_ID: Proposed row `G-7` is not an ID like G-001", out)
        self.assertIn("DUPLICATE_ID: G-018 appears in Approved and Proposed", out)
        self.assertIn('DUPLICATE_TERM: "context" -> "السياق" (G-010), "السياق" (G-020)', out)
        self.assertIn('CONFLICT: "status" -> "الحالة" (G-007), "الوضع" (G-021)', out)
        self.assertIn("DNT_OVERLAP: `Acme Portal` (G-022) is also under Do not translate", out)

        code2, out2, err2 = run_tool(self.root, "--lang", "ar", "--next-id")
        self.assertEqual(code2, 0, err2)
        self.assertIn("next_id: G-023", out2)
        self.assertIn("unnumbered: Audit trail -> مسار التدقيق (assign G-023)", out2)

        code3, out3, err3 = run_tool(self.root, "--lang", "ar", "--group")
        self.assertEqual(code3, 0, err3)
        self.assertIn("## Proposed\n### (none)\n- `G-020` Context -> السياق", out3)
        self.assertIn("### a.md\n", out3)
        self.assertIn("### b.md\n", out3)

    def test_helper_mode_argument_errors(self):
        doc = self._write_doc("HelperArg.md", "alpha alpha alpha\n")
        code, _, _ = run_tool(self.root, "--lang", "ar")
        self.assertEqual(code, 2)
        code2, _, _ = run_tool(self.root, str(doc), "--lang", "ar", "--check")
        self.assertEqual(code2, 2)
        code3, _, err3 = run_tool(self.root, "--lang", "fr", "--check")
        self.assertEqual(code3, 2)
        self.assertIn("no glossary file found", err3)

    def test_noise_filtering_skips_roster_and_filler_words(self):
        doc = self._write_doc(
            "Noise.md",
            "---\nstatus: draft\n---\n\n"
            "Sam and Sam Example use settlement ledger. Sam decided to use settlement ledger.\n"
            "Sam also decided to use settlement ledger today.\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar")
        self.assertEqual(code, 0, err)
        terms = {line.split("\t")[1]: int(line.split("\t")[0]) for line in out.splitlines()}
        self.assertEqual(terms.get("settlement ledger"), 3)
        for noise in ("sam", "sam example", "use", "decided", "also"):
            self.assertNotIn(noise, terms)

    def test_devanagari_combining_marks_stay_whole(self):
        cfg = self.root / "pmo/config.yaml"
        text = cfg.read_text(encoding="utf-8")
        text = text.replace("languages:\n", "languages:\n  draft: hi\n  hi: { label: HI, dir: ltr }\n")
        cfg.write_text(text, encoding="utf-8")
        doc = self._write_doc(
            "Hindi.md",
            "---\nstatus: draft\n---\n\n"
            "हिन्दी भाषा। हिन्दी भाषा। हिन्दी भाषा।\n"
            "खाता बही। खाता बही। खाता बही।\n",
        )
        code, out, err = run_tool(self.root, str(doc), "--lang", "ar")
        self.assertEqual(code, 0, err)
        terms = {line.split("\t")[1]: int(line.split("\t")[0]) for line in out.splitlines()}
        self.assertEqual(terms.get("हिन्दी भाषा"), 3)
        self.assertEqual(terms.get("खाता बही"), 3)


if __name__ == "__main__":
    unittest.main()
