"""Tests for scripts/scaffold.py. Run from the repo root: python3 -m unittest tests.test_scaffold"""
import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import docs_audit  # noqa: E402
import generate  # noqa: E402
import pmo_common as pc  # noqa: E402
import scaffold  # noqa: E402
import setup as setup_mod  # noqa: E402
import structure_check as sc  # noqa: E402
import where  # noqa: E402

STACK_HEADINGS = (
    "Routes, pages or screens",
    "Data models",
    "Permissions and auth",
    "Config and environments",
    "Tests",
    "List the API live",
)


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _fill_placeholders(text: str) -> str:
    return re.sub(r"\{\{[^{}]+\}\}", "Filled value", text)


class ScaffoldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.p = self.tmp / "acme"
        shutil.copytree(ROOT / "tests/fixtures/acme", self.p)

    def run_scaffold(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = scaffold.main([*args, "--project", str(self.p)])
            except ValueError as e:
                err.write(f"ERROR scaffold.py: ValueError: {e}\n")
                code = 2
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
        return code, out.getvalue(), err.getvalue()

    def test_override_en_dry_run_and_apply(self):
        before = _snapshot(self.p)
        code, out, err = self.run_scaffold("--override", "business-case")
        self.assertEqual(code, 0, err)
        self.assertIn("DRY RUN", out)
        self.assertIn("path: pmo/templates/business-case.md", out)
        self.assertIn("based_on: business-case@", out)
        self.assertEqual(_snapshot(self.p), before)

        code, out, err = self.run_scaffold("--override", "business-case", "--apply")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote pmo/templates/business-case.md", out)
        tpl = self.p / "pmo/templates/business-case.md"
        self.assertTrue(tpl.is_file())
        fm, _ = pc.split_front_matter(tpl.read_text(encoding="utf-8"), strict=True)
        self.assertRegex(str(fm.get("based_on")), r"^business-case@\d+$")

        # where.py picks up project override, docs_audit reports zero drift
        wout = io.StringIO()
        with contextlib.redirect_stdout(wout):
            wcode = where.main(["business-case", "--project", str(self.p)])
        self.assertEqual(wcode, 0)
        self.assertIn("template_source: project", wout.getvalue())
        self.assertIn("drift: no", wout.getvalue())

        cfg = pc.load_config(self.p)
        self.assertEqual(docs_audit.template_drift(self.p, cfg), [])

        # A document drafted from the scaffolded override passes structure_check
        doc = self.p / "pmo/documents/Business case.md"
        doc.write_text(_fill_placeholders(tpl.read_text(encoding="utf-8")), encoding="utf-8")
        sout = io.StringIO()
        with contextlib.redirect_stdout(sout):
            scode = sc.main([str(doc), "--project", str(self.p)])
        self.assertEqual(scode, 0, sout.getvalue())

    def test_override_ar_localizes_and_passes_structure_check(self):
        cfg_path = self.p / "pmo/config.yaml"
        text = cfg_path.read_text(encoding="utf-8")
        text = text.replace("  translations: [ar]\n", "  draft: ar\n  translations: []\n", 1)
        cfg_path.write_text(text, encoding="utf-8")

        code, out, err = self.run_scaffold("--override", "status-report", "--apply")
        self.assertEqual(code, 0, err)
        tpl = self.p / "pmo/templates/status-report.md"
        tpl_text = tpl.read_text(encoding="utf-8")
        self.assertIn("based_on: status-report@", tpl_text)
        # Arabic headings from ar.yaml
        self.assertIn("## الملخص", tpl_text)

        # Generate a status report against the localized override and check structure
        gout = io.StringIO()
        with contextlib.redirect_stdout(gout):
            gcode = generate.main([
                "status-report", "2026-04", "--project", str(self.p), "--as-of", "2026-04-15",
            ])
        self.assertEqual(gcode, 0, gout.getvalue())
        doc_rel = gout.getvalue().strip().splitlines()[0].removeprefix("wrote ").strip()
        doc_path = self.p / doc_rel
        # Replace remaining agent placeholders so structure_check passes cleanly
        doc_path.write_text(_fill_placeholders(doc_path.read_text(encoding="utf-8")), encoding="utf-8")
        sout = io.StringIO()
        with contextlib.redirect_stdout(sout):
            scode = sc.main([str(doc_path), "--project", str(self.p)])
        self.assertEqual(scode, 0, sout.getvalue())

    def test_override_unknown_lang_fails_cleanly(self):
        cfg_path = self.p / "pmo/config.yaml"
        text = cfg_path.read_text(encoding="utf-8")
        text = text.replace("languages:\n", "languages:\n  draft: xx\n", 1)
        cfg_path.write_text(text, encoding="utf-8")
        code, _, err = self.run_scaffold("--override", "status-report")
        self.assertEqual(code, 2)
        self.assertIn("strings file", err)

    def test_doc_type_dry_run_apply_and_structure_check(self):
        before = _snapshot(self.p)
        code, out, err = self.run_scaffold("--doc-type", "launch-checklist")
        self.assertEqual(code, 0, err)
        self.assertIn("DRY RUN", out)
        self.assertIn("path: pmo/templates/launch-checklist.md", out)
        self.assertIn("family: Planning", out)
        self.assertIn("checks:", out)
        self.assertEqual(_snapshot(self.p), before)

        code, out, err = self.run_scaffold("--doc-type", "launch-checklist", "--apply")
        self.assertEqual(code, 0, err)
        tpl = self.p / "pmo/templates/launch-checklist.md"
        self.assertTrue(tpl.is_file())
        fm, _ = pc.split_front_matter(tpl.read_text(encoding="utf-8"), strict=True)
        self.assertEqual(fm["type"], "launch-checklist")
        self.assertEqual(fm["template_version"], 1)
        self.assertTrue(fm.get("checks"))

        # Paste the printed config snippet into pmo/config.yaml and verify where.py + structure_check.py
        snippet = out.split("Add to pmo/config.yaml:\n", 1)[1]
        cfg_path = self.p / "pmo/config.yaml"
        cfg_path.write_text(cfg_path.read_text(encoding="utf-8") + "\n" + snippet, encoding="utf-8")

        wout = io.StringIO()
        with contextlib.redirect_stdout(wout):
            wcode = where.main(["launch-checklist", "--project", str(self.p)])
        self.assertEqual(wcode, 0)
        self.assertIn("template_source: project", wout.getvalue())

        doc = self.p / "pmo/documents/Launch checklist.md"
        doc.write_text(_fill_placeholders(tpl.read_text(encoding="utf-8")), encoding="utf-8")
        sout = io.StringIO()
        with contextlib.redirect_stdout(sout):
            scode = sc.main([str(doc), "--project", str(self.p)])
        self.assertEqual(scode, 0, sout.getvalue())

    def test_doc_type_existing_rejected(self):
        code, _, err = self.run_scaffold("--doc-type", "status-report")
        self.assertEqual(code, 2)
        self.assertIn("--override", err)

    def test_stack_custom_and_shipped_override(self):
        before = _snapshot(self.p)
        code, out, err = self.run_scaffold("--stack", "remix")
        self.assertEqual(code, 0, err)
        self.assertIn("DRY RUN", out)
        self.assertIn("path: pmo/playbooks/stacks/remix.md", out)
        self.assertIn("stacks:", out)
        self.assertEqual(_snapshot(self.p), before)

        code, out, err = self.run_scaffold("--stack", "remix", "--apply")
        self.assertEqual(code, 0, err)
        sf = self.p / "pmo/playbooks/stacks/remix.md"
        self.assertTrue(sf.is_file())
        text = sf.read_text(encoding="utf-8")
        fm, body = pc.split_front_matter(text, strict=True)
        self.assertEqual(fm["playbook_version"], 1)
        self.assertNotIn("{{", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertNotIn(".env*", text)
        self.assertIn("Detected by: ", body)
        self.assertIn("Checked against: ", body)
        h2s = tuple(line[3:].strip() for line in body.splitlines() if line.startswith("## "))
        self.assertEqual(h2s, STACK_HEADINGS)

        # Overriding a shipped stack copies it with based_on and passes docs_audit with zero drift
        code, _, err = self.run_scaffold("--stack", "django", "--apply")
        self.assertEqual(code, 0, err)
        django_file = self.p / "pmo/playbooks/stacks/django.md"
        fm2, _ = pc.split_front_matter(django_file.read_text(encoding="utf-8"), strict=True)
        self.assertEqual(fm2.get("based_on"), "stacks/django@1")
        cfg = pc.load_config(self.p)
        self.assertEqual(docs_audit.playbook_drift(self.p, cfg), [])

    def test_strings_new_and_shipped_language(self):
        before = _snapshot(self.p)
        code, out, err = self.run_scaffold("--strings", "fr")
        self.assertEqual(code, 0, err)
        self.assertIn("DRY RUN", out)
        self.assertIn("path: pmo/i18n/fr.yaml", out)
        self.assertIn("strings: pmo/i18n/fr.yaml", out)
        self.assertEqual(_snapshot(self.p), before)

        code, out, err = self.run_scaffold("--strings", "fr", "--apply")
        self.assertEqual(code, 0, err)
        fr_path = self.p / "pmo/i18n/fr.yaml"
        self.assertTrue(fr_path.is_file())
        data = pc.load_yaml(fr_path.read_text(encoding="utf-8"))
        self.assertEqual(data["meta"]["label"], "FR")
        self.assertEqual(data["meta"]["dir"], "ltr")
        self.assertIs(data["meta"]["complete"], False)
        all_keys, _ = pc.known_english_keys()
        self.assertEqual(set(data["strings"].keys()), all_keys)
        self.assertTrue(all(v == "" for v in data["strings"].values()))

        # Shipped language pre-fills translations and enums
        code, _, err = self.run_scaffold("--strings", "ar", "--apply")
        self.assertEqual(code, 0, err)
        ar_data = pc.load_yaml((self.p / "pmo/i18n/ar.yaml").read_text(encoding="utf-8"))
        self.assertEqual(ar_data["meta"]["dir"], "rtl")
        self.assertIs(ar_data["meta"]["complete"], True)
        self.assertEqual(ar_data["strings"]["Summary"], "الملخص")
        self.assertIn("enums", ar_data)

        # YAML boolean-like language code is quoted in the snippet
        code, out, err = self.run_scaffold("--strings", "no")
        self.assertEqual(code, 0, err)
        self.assertIn('"no":', out)

        # A code YAML reads as a boolean stays text in meta.label
        code, _, err = self.run_scaffold("--strings", "no", "--apply")
        self.assertEqual(code, 0, err)
        self.assertEqual(pc.load_yaml((self.p / "pmo/i18n/no.yaml").read_text(encoding="utf-8"))["meta"]["label"], "NO")

        # English is refused
        code, _, err = self.run_scaffold("--strings", "en")
        self.assertEqual(code, 2)

    def test_unfilled_strings_file_falls_back_to_english(self):
        code, _, err = self.run_scaffold("--strings", "fr", "--apply")
        self.assertEqual(code, 0, err)
        cfg_path = self.p / "pmo/config.yaml"
        text = cfg_path.read_text(encoding="utf-8")
        text = text.replace("  translations: [ar]\n", "  draft: fr\n  translations: []\n  fr: {strings: pmo/i18n/fr.yaml}\n", 1)
        cfg_path.write_text(text, encoding="utf-8")

        gout = io.StringIO()
        with contextlib.redirect_stdout(gout):
            gcode = generate.main(["status-report", "2026-04", "--project", str(self.p), "--as-of", "2026-04-15"])
        self.assertEqual(gcode, 0, gout.getvalue())
        doc = self.p / gout.getvalue().splitlines()[0].removeprefix("wrote ").strip()
        self.assertIn("## Summary", doc.read_text(encoding="utf-8"))
        doc.write_text(_fill_placeholders(doc.read_text(encoding="utf-8")), encoding="utf-8")
        sout = io.StringIO()
        with contextlib.redirect_stdout(sout):
            scode = sc.main([str(doc), "--project", str(self.p)])
        self.assertEqual(scode, 0, sout.getvalue())

    def test_refuses_to_overwrite(self):
        code, _, err = self.run_scaffold("--doc-type", "brief", "--apply")
        self.assertEqual(code, 0, err)
        tpl = self.p / "pmo/templates/brief.md"
        tpl.write_text("# Hand-edited\n", encoding="utf-8")

        for extra in (("--apply",), ()):
            code, _, err = self.run_scaffold("--doc-type", "brief", *extra)
            self.assertEqual(code, 3)
            self.assertIn("already exists", err)
            self.assertEqual(tpl.read_text(encoding="utf-8"), "# Hand-edited\n")

    def test_rejects_path_traversal_and_unsafe_names(self):
        before = _snapshot(self.p)
        bad_cases = [
            ("--override", "../status-report"),
            ("--override", "a/b"),
            ("--override", "Status-Report"),
            ("--doc-type", "../evil"),
            ("--doc-type", "a/b"),
            ("--doc-type", "Bad_Name"),
            ("--doc-type", "-leading"),
            ("--stack", "../evil"),
            ("--stack", "Next.js"),
            ("--stack", "a\\b"),
            ("--strings", "../fr"),
            ("--strings", "fr/ca"),
            ("--strings", "FR"),
            ("--strings", "a"),
        ]
        for flag, val in bad_cases:
            with self.subTest(flag=flag, val=val):
                code, _, _ = self.run_scaffold(flag, val, "--apply")
                self.assertEqual(code, 2)
        self.assertEqual(_snapshot(self.p), before)

        # Symlinked destination directory leaving the project is refused
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside)
        (self.p / "pmo/templates").symlink_to(outside)
        code, _, err = self.run_scaffold("--doc-type", "escape-test", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("inside the project", err)
        self.assertFalse((outside / "escape-test.md").exists())

    def test_help_and_not_pre_approved(self):
        p = subprocess.run(
            [sys.executable, str(SCRIPTS / "scaffold.py"), "--help"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        for flag in ("--override", "--doc-type", "--stack", "--strings", "--apply", "--project"):
            self.assertIn(flag, p.stdout)

        # Safety rule 3: scaffold.py is NOT pre-approved
        skill_text = (pc.SKILL / "SKILL.md").read_text(encoding="utf-8")
        fm, _ = pc.split_front_matter(skill_text, strict=True)
        self.assertNotIn("scaffold.py", fm.get("allowed-tools", ""))
        self.assertNotIn("scaffold", setup_mod.ALLOW_SCRIPTS)


if __name__ == "__main__":
    unittest.main()
