"""Tests for i18n framework, localized generators, views, checks and assets/i18n/*.yaml sync. Run from the repo root: python3 -m unittest tests.test_i18n_generators"""
import ast
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
ACME = REPO / "tests/fixtures/acme"
FIXTURE_ZZ = REPO / "tests/fixtures/i18n/zz.yaml"
sys.path.insert(0, str(SCRIPTS))
import pmo_common as pc  # noqa: E402
import parity_check  # noqa: E402
import structure_check  # noqa: E402


def run_script(script, root, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--project", str(root), *args],
        capture_output=True, text=True, encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def set_languages(root: Path, yaml_block: str):
    cfg = root / "pmo/config.yaml"
    text = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg.read_text(encoding="utf-8"))
    cfg.write_text(text + "\n" + yaml_block.strip() + "\n", encoding="utf-8")


class I18nGeneratorsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)

    def _gen_args(self, doc_type):
        if doc_type in ("status-report", "team-checklist", "delivery-report", "budget-report", "defect-gap-report", "capacity-plan"):
            return (doc_type, "2026-03", "--as-of", "2026-03-15")
        if doc_type in ("stage-plan", "gate-review"):
            return (doc_type, "--from", "2026-03-01", "--to", "2026-03-31", "--as-of", "2026-03-15")
        entry_ids = {"statement-of-work": "VND-001", "product-description": "GL-001", "change-request": "CR-001", "meeting-minutes": "MTG-001"}
        if doc_type in entry_ids:
            return (doc_type, "--entry", entry_ids[doc_type], "--as-of", "2026-03-15")
        return (doc_type, "--as-of", "2026-03-15")

    def test_en_generators_keep_english_output(self):
        cfg = pc.load_config(self.root)
        gen_types = sorted(dt for dt, info in cfg["doc_types"].items() if info.get("generator") is True)
        self.assertGreaterEqual(len(gen_types), 18)
        for dt in gen_types:
            with self.subTest(doc_type=dt):
                code, out, err = run_script("generate.py", self.root, *self._gen_args(dt), "--stdout")
                self.assertEqual(code, 0, err)
                self.assertNotIn("## الملخص", out)
                self.assertIn(f"type: {dt}", out)

    def test_ar_end_to_end_generate_structure_finish(self):
        set_languages(self.root, "languages:\n  draft: ar\n")
        doc_path = self.root / "pmo/documents/Decision log.md"
        doc_path.unlink(missing_ok=True)
        # decision-log has no agent placeholders -> generates, passes structure_check, finishes cleanly
        code, out, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        text = doc_path.read_text(encoding="utf-8")
        self.assertIn("## الملخص", text)
        self.assertIn("## القرارات", text)
        self.assertIn("## الأسئلة المفتوحة", text)
        self.assertIn("| المعرّف | القرار | الحالة | التاريخ | صاحب القرار |", text)
        # Enum display value translated while register stays English
        self.assertIn("مقبول", text)
        self.assertIn("status: accepted", (self.root / "pmo/registers/decisions.yaml").read_text(encoding="utf-8"))

        code, out, err = run_script("structure_check.py", self.root, str(doc_path))
        self.assertEqual(code, 0, out + err)

        code, out, err = run_script("finish.py", self.root, str(doc_path), "--as-of", "2026-03-15")
        self.assertEqual(code, 0, out + err)
        finished = doc_path.read_text(encoding="utf-8")
        self.assertIn("status: finished", finished)
        self.assertNotIn("<!--", finished)

        # status-report in Arabic shows Arabic headings, columns, RAG and empty words
        code, sr, err = run_script("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## التقدم حسب الأولوية", sr)
        self.assertIn("## التقدم حسب الفريق", sr)
        self.assertIn("## المخطط تالياً", sr)
        self.assertIn("## المعالم", sr)
        self.assertIn("المهمة ذات الأولوية القصوى T-001 متأخرة", sr)
        self.assertNotIn("is overdue", sr)
        self.assertIn("| الأولوية | المكتمل / الإجمالي |", sr)

    def test_ar_render_views_and_overdue_and_docs_audit(self):
        set_languages(self.root, "languages:\n  draft: ar\n")
        code, out, err = run_script("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        tasks_view = (self.root / "pmo/views/tasks.md").read_text(encoding="utf-8")
        self.assertIn("# المهام", tasks_view)
        self.assertIn("## حسب الأولوية", tasks_view)
        cat_view = (self.root / "pmo/views/catalogue.md").read_text(encoding="utf-8")
        self.assertIn("# الفهرس", cat_view)
        self.assertIn("| نوع المستند | العنوان | العائلة |", cat_view)

        code, ov, err = run_script("overdue.py", self.root, "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertIn("# المتأخرات - حتى 2026-03-15", ov)
        self.assertIn("## المهام المتأخرة", ov)
        self.assertIn("## المخاطر المفتوحة", ov)

        code, da, err = run_script("docs_audit.py", self.root, "--as-of", "2026-03-15")
        self.assertIn("# تدقيق المستندات - 2026-03-15", da)
        self.assertIn("## البيانات الافتتاحية", da)

    def test_parity_check_on_translated_generated_file_and_empty_rows(self):
        set_languages(self.root, "languages:\n  draft: en\n  translations: [ar]\n  en: {label: EN, dir: ltr}\n  ar: {label: AR, dir: rtl}\n")
        orig = self.root / "pmo/documents/Decision log.md"
        orig.unlink(missing_ok=True)
        # Generate English decision-log
        code, _, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        # Generate Arabic version of the same decision-log in a temp copy and place as translation
        ar_root = self.tmp / "acme_ar"
        shutil.copytree(ACME, ar_root)
        set_languages(ar_root, "languages:\n  draft: ar\n")
        code, ar_text, err = run_script("generate.py", ar_root, "decision-log", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        ar_text = ar_text.replace("type: decision-log\n", 'type: decision-log\ntranslation_of: "Decision log.md"\nlang: ar\ndir: rtl\n', 1)
        trans = self.root / "pmo/documents/Decision log.ar.md"
        trans.write_text(ar_text, encoding="utf-8")

        code, out, err = run_script("parity_check.py", self.root, str(trans))
        self.assertEqual(code, 0, out + err)

        # Empty-row markers ("None" vs "لا يوجد") pass parity_check
        orig_empty = "---\ntype: decision-log\n---\n# Title\n\n## Summary\n| ID | Decision |\n|---|---|\n| None | |\n"
        trans_empty = "---\ntype: decision-log\nlang: ar\n---\n# العنوان\n\n## الملخص\n| المعرّف | القرار |\n|---|---|\n| لا يوجد | |\n"
        cfg = pc.load_config(self.root)
        errs = parity_check.compare(orig_empty, trans_empty, pc.languages(cfg)["info"]["ar"], cfg, root=self.root)
        self.assertEqual(errs, [])

    def test_project_strings_override_and_unused_key_warning(self):
        custom = self.root / "pmo/data/ar-custom.yaml"
        custom.parent.mkdir(parents=True, exist_ok=True)
        custom.write_text(
            'strings:\n  "Summary": "ملخص مخصص"\n  "No Such English Key": "مفتاح غير مستخدم"\n',
            encoding="utf-8",
        )
        set_languages(self.root, "languages:\n  draft: ar\n  ar:\n    strings: pmo/data/ar-custom.yaml\n")
        code, out, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## ملخص مخصص", out)

        code, sc_out, sc_err = run_script("structure_check.py", self.root)
        self.assertIn("unused key(s) in strings file", sc_out)
        self.assertIn("No Such English Key", sc_out)

        code, da_out, da_err = run_script("docs_audit.py", self.root, "--as-of", "2026-03-15")
        self.assertIn("No Such English Key", da_out)

    def test_missing_strings_file_exits_2(self):
        set_languages(self.root, "languages:\n  draft: xx\n  xx: {label: XX, dir: ltr}\n")
        code, _, err = run_script("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("languages.xx.strings", err)

    def test_no_strings_file_keeps_english_views_and_overdue(self):
        run_script("render_views.py", self.root)
        english = (self.root / "pmo/views/tasks.md").read_text(encoding="utf-8")
        set_languages(self.root, 'languages:\n  draft: ur\n  ur: {label: UR, dir: rtl, digits: "۰۱۲۳۴۵۶۷۸۹"}\n')
        for script in ("render_views.py", "overdue.py"):
            with self.subTest(script=script):
                code, out, err = run_script(script, self.root)
                self.assertEqual(code, 0, out + err)
                self.assertIn("no strings file for language `ur`; written in English", err)
        self.assertEqual((self.root / "pmo/views/tasks.md").read_text(encoding="utf-8"), english)

    def test_meta_precedence_config_then_project_file_then_shipped(self):
        custom = self.root / "pmo/data/ar.yaml"
        custom.parent.mkdir(parents=True, exist_ok=True)
        custom.write_text('meta: {label: FILE, decimal: ","}\n', encoding="utf-8")
        set_languages(self.root, 'languages:\n  draft: ar\n  ar:\n    strings: pmo/data/ar.yaml\n')
        info = pc.languages(pc.load_config(self.root))["info"]["ar"]
        self.assertEqual((info["label"], info["decimal"], info["dir"]), ("FILE", ",", "rtl"))
        set_languages(self.root, 'languages:\n  draft: ar\n  ar:\n    label: CFG\n    strings: pmo/data/ar.yaml\n')
        self.assertEqual(pc.languages(pc.load_config(self.root))["info"]["ar"]["label"], "CFG")

    def test_region_fallback_and_meta_defaults(self):
        set_languages(self.root, "languages:\n  draft: ar-EG\n")
        cfg = pc.load_config(self.root)
        info = pc.languages(cfg)["info"]["ar-EG"]
        self.assertEqual(info.get("dir"), "rtl")
        self.assertEqual(info.get("label"), "AR")
        code, out, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## الملخص", out)

        set_languages(self.root, "languages:\n  draft: ar\n")
        cfg2 = pc.load_config(self.root)
        self.assertEqual(pc.languages(cfg2)["info"]["ar"]["dir"], "rtl")

    def test_decimal_mark_and_digits_formatting(self):
        set_languages(self.root, 'languages:\n  draft: ar\n  ar:\n    decimal: ","\n    digits: "٠١٢٣٤٥٦٧٨٩"\n')
        cfg = pc.load_config(self.root)
        i18n = pc.load_i18n(self.root, cfg, "ar")
        self.assertEqual(pc.fmt_amount(1.5, i18n=i18n), "١,٥")
        # parity_check normalise reads decimal as '.' and converts digits back to ASCII
        self.assertEqual(parity_check.normalise("١,٥", pc.languages(cfg)["info"]["ar"]), "1.5")

        # Dates and IDs stay ASCII digits in generated output while counts use localized digits
        code, out, err = run_script("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("2026-03-15", out)
        self.assertIn("T-001", out)

    def test_manual_override_reverse_heading_lookup_and_nfc(self):
        set_languages(self.root, "languages:\n  draft: ar\n")
        # Write a project override with hand-translated Arabic headings (including NFD decomposed chars)
        tpl = pc.localize_template(pc.load_config(self.root), "decision-log", "ar", root=self.root)
        override = self.root / "pmo/templates/decision-log.md"
        override.parent.mkdir(parents=True, exist_ok=True)
        override.write_text(tpl, encoding="utf-8")
        code, out, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("DEC-001", out)
        # NFC normalization in structure_check.norm
        self.assertEqual(structure_check.norm("e\u0301"), structure_check.norm("\u00e9"))

    def test_synthetic_ltr_partial_language_end_to_end(self):
        dst = self.root / "pmo/data/zz.yaml"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FIXTURE_ZZ, dst)
        set_languages(self.root, "languages:\n  draft: zz\n  zz:\n    strings: pmo/data/zz.yaml\n")  # label, dir, decimal come from the file
        doc_path = self.root / "pmo/documents/Decision log.md"
        doc_path.unlink(missing_ok=True)
        # Generate decision-log (misses one key intentionally -> fallback notice printed)
        code, out, err = run_script("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertIn("partial; fell back to English for:", err)
        self.assertIn("- **Supersedes / related:** {related}", err)
        text = doc_path.read_text(encoding="utf-8")
        self.assertIn("## ZZ-Summary", text)
        self.assertIn("## ZZ-Decisions", text)
        self.assertIn("zz-accepted", text)

        code, sc_out, sc_err = run_script("structure_check.py", self.root, str(doc_path))
        self.assertEqual(code, 0, sc_out + sc_err)
        code, fin_out, fin_err = run_script("finish.py", self.root, str(doc_path), "--as-of", "2026-03-15")
        self.assertEqual(code, 0, fin_out + fin_err)

        code, rv_out, rv_err = run_script("render_views.py", self.root)
        self.assertEqual(code, 0, rv_out + rv_err)
        info = pc.languages(pc.load_config(self.root))["info"]["zz"]
        self.assertEqual((info["label"], info["dir"]), ("ZZ", "ltr"))
        self.assertEqual(parity_check.normalise("1,5", info), "1.5")

        # Comma decimal works in synthetic language
        i18n = pc.load_i18n(self.root, pc.load_config(self.root), "zz")
        self.assertEqual(pc.fmt_amount(1.5, i18n=i18n), "1,5")


class I18nSyncTests(unittest.TestCase):
    def test_every_literal_lookup_key_is_known(self):
        known = pc.known_english_keys()[0]
        unknown = []
        for path in sorted(SCRIPTS.glob("*.py")):
            for node in ast.walk(ast.parse(pc.read(path))):
                if isinstance(node, ast.Call) and node.args:
                    name = getattr(node.func, "attr", getattr(node.func, "id", ""))
                    for arg in node.args[:2 if name == "say" else 1]:
                        if name in ("t", "tr", "say") and isinstance(arg, ast.Constant) and arg.value not in known:
                            unknown.append(f"{path.name}:{node.lineno} {arg.value!r}")
        self.assertEqual(unknown, [])

    def test_all_shipped_i18n_files_in_sync(self):
        i18n_files = sorted((REPO / "skills/pmo-docs/assets/i18n").glob("*.yaml"))
        self.assertTrue(i18n_files, "expected at least one shipped i18n file (ar.yaml)")
        all_keys, heading_keys = pc.known_english_keys()
        default_cfg = pc.load_yaml(pc.read(REPO / "skills/pmo-docs/assets/config.default.yaml"))
        vocab = default_cfg.get("vocab") or {}
        ph_rx = re.compile(r"\{\{[^{}]+\}\}|\{[A-Za-z0-9_]+\}")

        for path in i18n_files:
            with self.subTest(file=path.name):
                data = pc.load_yaml(pc.read(path))
                self.assertIsInstance(data, dict)
                meta = data.get("meta")
                self.assertIsInstance(meta, dict)
                self.assertIn("label", meta)
                self.assertIn(meta.get("dir"), ("ltr", "rtl"))
                strings = data.get("strings")
                self.assertIsInstance(strings, dict)

                # No orphan keys
                orphans = sorted(set(strings) - all_keys)
                self.assertEqual(orphans, [], f"{path.name} has orphan keys: {orphans[:10]}")

                # No missing keys for complete: true languages
                if meta.get("complete") is True:
                    missing = sorted(all_keys - set(strings))
                    self.assertEqual(missing, [], f"{path.name} is complete: true but missing keys: {missing[:10]}")

                # Same placeholders in every translation
                for k, v in strings.items():
                    self.assertIsInstance(v, str, f"{path.name}: {k!r} must map to text")
                    self.assertEqual(sorted(ph_rx.findall(k)), sorted(ph_rx.findall(v)), f"{path.name}: placeholder mismatch for {k!r}")

                # Unique heading translations (NFC, case-insensitive)
                seen = {}
                for h in sorted(heading_keys):
                    if h not in strings:
                        continue
                    tr = unicodedata.normalize("NFC", strings[h]).casefold()
                    self.assertNotIn(tr, seen, f"{path.name}: duplicate heading translation {strings[h]!r} for {seen.get(tr)!r} and {h!r}")
                    seen[tr] = h

                # Enum keys and values exist in config.default.yaml vocab
                for vk, vm in (data.get("enums") or {}).items():
                    self.assertIn(vk, vocab, f"{path.name}: unknown vocab {vk!r}")
                    self.assertIsInstance(vm, dict)
                    for ev in vm:
                        self.assertIn(ev, vocab[vk], f"{path.name}: unknown value {ev!r} in vocab.{vk}")

    def test_all_default_templates_localize_to_ar_without_english_labels(self):
        cfg = pc.default_config()
        i18n = pc.load_i18n(None, cfg, "ar")
        tpl_dir = REPO / "skills/pmo-docs/assets/templates"
        leaks = []
        for dt, info in sorted(cfg["doc_types"].items()):
            raw = pc.read(tpl_dir / info.get("template", f"{dt}.md"))
            self.assertEqual(pc.localize_template(cfg, dt, "en"), raw, f"en output changed for {dt}")
            text = pc.localize_template(cfg, dt, "ar", i18n=i18n)
            _, body = pc.split_front_matter(text, strict=True)
            in_comment = False
            in_fence = None
            for lineno, line in enumerate(body.splitlines(), 1):
                if in_comment:
                    if "-->" in line:
                        in_comment = False
                    continue
                if line.lstrip().startswith("<!--"):
                    if "-->" not in line:
                        in_comment = True
                    continue
                mf = re.match(r"^ {0,3}(```|~~~)", line)
                if mf:
                    marker = mf.group(1)
                    in_fence = None if in_fence == marker else (marker if in_fence is None else in_fence)
                    continue
                if in_fence is not None:
                    continue
                cleaned = re.sub(r"\{\{[^{}]*\}\}|`[^`]*`", "", line)
                cleaned = re.sub(r"\b(?:RACI|[RACI])\b", "", cleaned)
                if re.search(r"[A-Za-z]{2,}", cleaned):
                    leaks.append(f"{dt}:{lineno}: {line}")
        self.assertEqual(leaks, [], "English labels left in Arabic templates:\n" + "\n".join(leaks))


if __name__ == "__main__":
    unittest.main()
