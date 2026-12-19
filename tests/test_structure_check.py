"""Tests for scripts/structure_check.py on a copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest discover tests"""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import translation_fixture as tf  # noqa: E402
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts"))
import pmo_common as pc  # noqa: E402
import structure_check as sc  # noqa: E402

TPL = """---
type: roadmap
template_version: 2
period: "{{period}}"
checks:
  - {kind: required_cells, section: Milestones, columns: [Owner, Due]}
  - {kind: equal_count, rows_in: Index, headings_in: Entries, level: 4}
  - {kind: listed_have_sections, listed_in: Screens, sections_in: Walkthrough, level: 3}
---
# Roadmap {{period}}

## Milestones
| ID | Owner | Due |
|---|---|---|
| M-001 | a | b |

## Index
| N | Name |
|---|---|
| 1 | x |

## Entries
### Group
#### One

## Screens
| Screen |
|---|
| Login |

## Walkthrough
### Login

## {{team}} notes
"""
GOOD = """---
type: roadmap
template_version: 2
period: 2026-03
---
# Roadmap 2026-03

## Milestones
| ID | Owner | Due |
|---|---|---|
| M-001 | sam | 2026-04-01 |
| None | | |

## Index
| N | Name |
|---|---|
| 1 | x |

## Entries
### Group
#### One

## Screens
| Screen |
|---|
| Login |
| Orders |

## Walkthrough
### Login
### Orders (list)

## Backend notes
"""


class StructureCheck(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        shutil.copytree(REPO / "tests/fixtures/acme/pmo", self.root / "pmo")
        (self.root / "pmo/templates").mkdir(exist_ok=True)
        (self.root / "pmo/templates/roadmap.md").write_text(TPL, encoding="utf-8")
        self.addCleanup(shutil.rmtree, self.root)
        self.cfg = pc.load_config(self.root)

    def run_check(self, text):
        return sc.check(self.root, self.cfg, text)

    def errs(self, text):
        return " | ".join(self.run_check(text)[0])

    def test_suggest_lists_missing_headings_and_renames(self):
        bad = GOOD.replace("## Index", "## Contents").replace("## Walkthrough\n### Login\n### Orders (list)\n", "")
        hints = []
        errors, _ = sc.check(self.root, self.cfg, bad, hints)
        self.assertTrue(errors)
        self.assertEqual(hints, ["add `## Index` (or rename `## Contents`)", "add `## Walkthrough`", "add `### Login`"])
        for hints in ([], None):  # no hints for a clean document, and the errors do not depend on asking for them
            self.assertEqual(sc.check(self.root, self.cfg, GOOD, hints), ([], []))
            self.assertEqual(hints or [], [])
        self.assertEqual(sc.check(self.root, self.cfg, bad, [])[0], sc.check(self.root, self.cfg, bad)[0])

    def test_suggest_flag_prints_hints_and_keeps_exit_code(self):
        doc = self.root / "bad.md"
        doc.write_text(GOOD.replace("## Index", "## Contents"), encoding="utf-8")
        for flag in ([], ["--suggest"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = sc.main(["--project", str(self.root), *flag, str(doc)])
            self.assertEqual(code, 1)
            self.assertEqual("hint " in out.getvalue(), bool(flag))
        self.assertIn("(or rename `## Contents`)", out.getvalue())

    def test_good_document_is_clean(self):
        self.assertEqual(self.run_check(GOOD), ([], []))

    def test_checks_come_from_template_not_draft(self):
        # a draft that declares no checks (or its own lenient ones) is still held to the template's
        bad = GOOD.replace("| sam | 2026-04-01 |", "| | 2026-04-01 |").replace("template_version: 2\n", "template_version: 2\nchecks: []\n")
        self.assertIn("Owner empty", self.errs(bad))

    def test_doc_type_without_template_key_uses_type_name(self):
        # where.py and generate.py default the template to <type>.md; the structure check must too
        self.cfg["doc_types"]["roadmap"].pop("template", None)
        self.assertEqual(self.run_check(GOOD), ([], []))

    def test_required_cells_and_none_row(self):
        self.assertIn("row `M-001`: Owner empty", self.errs(GOOD.replace("sam", "")))
        self.assertIn("column `Due` missing", self.errs(GOOD.replace("| ID | Owner | Due |", "| ID | Owner | Date |", 1)))

    def test_equal_count(self):
        self.assertIn("has 2 rows but `Entries` has 1", self.errs(GOOD.replace("| 1 | x |", "| 1 | x |\n| 2 | y |")))

    def test_listed_have_sections(self):
        self.assertIn("no level-3 heading for `Orders`", self.errs(GOOD.replace("### Orders (list)\n", "")))

    def test_check_naming_missing_section_fails(self):
        e = self.errs(GOOD.replace("## Index", "## Renamed index"))
        self.assertIn("section `Index` not found", e)
        self.assertIn("heading `## Index` is missing", e)

    def test_bad_template_check_is_reported(self):
        (self.root / "pmo/templates/roadmap.md").write_text(TPL.replace("kind: equal_count", "kind: nope"), encoding="utf-8")
        self.assertIn("unknown kind", self.errs(GOOD))

    def test_missing_template(self):
        self.cfg["doc_types"]["roadmap"]["template"] = "no-such-template.md"
        self.assertIn("template no-such-template.md not found", self.errs(GOOD))

    def test_front_matter_basics(self):
        self.assertIn("type `nope` is not a doc type", self.errs(GOOD.replace("type: roadmap", "type: nope")))
        self.assertIn("key `period` missing", self.errs(GOOD.replace("period: 2026-03\n", "")))
        self.assertIn("not valid YAML", self.errs("---\nperiod: {{x}}\n---\n# t\n"))
        self.assertEqual(self.run_check("# plain\n")[0], [])
        self.assertIn("template_version 1 differs", " ".join(self.run_check(GOOD.replace("version: 2", "version: 1"))[1]))

    def test_headings_order_columns_leftovers(self):
        idx, ent = "## Index\n| N | Name |\n|---|---|\n| 1 | x |\n\n", "## Entries\n### Group\n#### One\n\n"
        self.assertIn("heading `## Entries` is out of order", self.errs(GOOD.replace(idx + ent, ent + idx)))
        self.assertIn("table columns", self.errs(GOOD.replace("| N | Name |", "| N | Title |")))
        self.assertIn("{{placeholder}}", self.errs(GOOD + "\n{{todo}}\n"))
        self.assertIn("HTML comment", self.errs(GOOD + "\n<!-- note -->\n"))
        self.assertIn("duplicate IDs in one table: M-001", self.errs(GOOD.replace("| None | | |", "| M-001 | a | b |")))

    def test_draft_keeps_its_comments(self):
        draft = GOOD.replace("type: roadmap", "type: roadmap\nstatus: draft") + "\n<!-- note -->\n"
        errors, warns = self.run_check(draft)
        self.assertFalse(any("HTML comment" in e for e in errors))
        self.assertTrue(any("template comments are kept in a draft" in w for w in warns))
        finished = GOOD.replace("type: roadmap", "type: roadmap\nstatus: finished") + "\n<!-- note -->\n"
        self.assertIn("HTML comment", self.errs(finished))

    def test_duplicate_ids_in_backticks(self):
        self.assertEqual(sc.duplicate_ids("| ID |\n|---|\n| `DEC-001` |\n| `DEC-001` |\n"), ["DEC-001"])

    def test_invalid_template_front_matter_is_an_error(self):
        (self.root / "pmo/templates/roadmap.md").write_text("---\nperiod: {{x}}\n---\n# t\n", encoding="utf-8")
        self.assertIn("template front matter invalid", self.errs(GOOD))

    def test_placeholder_in_front_matter_is_found_and_fences_are_ignored(self):
        self.assertIn("{{placeholder}}", self.errs(GOOD.replace("period: 2026-03", 'period: "{{period}}"')))
        self.assertNotIn("{{placeholder}}", self.errs(GOOD + "\n```\n{{ok}}\n```\n"))

    def test_placeholder_inside_an_html_comment_is_not_a_leftover(self):
        self.assertNotIn("{{placeholder}}", self.errs(GOOD + "\n<!-- {{title}} names the work -->\n"))

    def test_front_matter_that_is_not_a_map_or_has_non_text_type(self):
        self.assertIn("not valid YAML", self.errs("---\n- a\n- b\n---\n# t\n"))
        self.assertIn("is not a doc type", self.errs(GOOD.replace("type: roadmap", "type: [roadmap]")))

    def test_missing_project_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            sc.main(["--project", str(self.root / "nope")])
        self.assertEqual(cm.exception.code, 2)

    def test_cli_exit_codes(self):
        d = self.root / "pmo/documents"
        (d / "Roadmap.md").write_text(GOOD, encoding="utf-8")
        for f in d.glob("*.md"):
            if f.name != "Roadmap.md":
                f.unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sc.main(["--project", str(self.root)]), 0)
            (d / "Roadmap.md").write_text(GOOD + "<!-- x -->\n", encoding="utf-8")
            self.assertEqual(sc.main(["--project", str(self.root)]), 1)
            with self.assertRaises(SystemExit) as cm:
                sc.main(["--help"])
        self.assertEqual(cm.exception.code, 0)

    def test_translation_is_not_compared_with_template_headings(self):
        dec_log = (REPO / "tests/fixtures/acme/pmo/documents/Decision log.md").read_text(encoding="utf-8")
        trans_text = tf.make_translation(dec_log)
        errors, warns = self.run_check(trans_text)
        self.assertEqual(errors, [])

    def test_translation_with_leftover_comment_fails(self):
        dec_log = (REPO / "tests/fixtures/acme/pmo/documents/Decision log.md").read_text(encoding="utf-8")
        trans_text = tf.make_translation(dec_log).replace("status: draft", "status: finished") + "\n<!-- author comment -->\n"
        errors, warns = self.run_check(trans_text)
        self.assertTrue(any("HTML comment" in e for e in errors))

    def test_translation_draft_keeps_its_comments(self):
        dec_log = (REPO / "tests/fixtures/acme/pmo/documents/Decision log.md").read_text(encoding="utf-8")
        trans_text = tf.make_translation(dec_log).replace("status: finished", "status: draft") + "\n<!-- author comment -->\n"
        errors, warns = self.run_check(trans_text)
        self.assertEqual(errors, [])
        self.assertTrue(any("template comments are kept in a draft" in w for w in warns))

    def test_document_without_translation_of_checked_as_before(self):
        self.assertIn("heading `## Index` is missing", self.errs(GOOD.replace("## Index", "## Other")))

    def test_symlink_out_of_project_is_not_read(self):
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside)
        secret = outside / "secret.md"
        secret.write_text("---\ntype: SECRET-TYPE\n---\n# x\n", encoding="utf-8")
        (self.root / "pmo/documents/evil.md").symlink_to(secret)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sc.main(["--project", str(self.root)])
        self.assertNotIn("SECRET-TYPE", out.getvalue())
        self.assertNotIn("evil.md", out.getvalue())

    def test_type_text_is_escaped_in_the_error_line(self):
        self.assertEqual(self.errs(GOOD.replace("type: roadmap", "type: <img src=x>")), "front matter type `&lt;img src=x>` is not a doc type in the config")

    def test_draft_with_editor_passes(self):
        draft = GOOD.replace("period: 2026-03\n", "period: 2026-03\neditor: alice\n")
        self.assertEqual(self.run_check(draft), ([], []))

    def test_charter_with_optional_version_passes_and_finish_keeps_it(self):
        import re
        import subprocess
        tpl = (REPO / "skills/pmo-docs/assets/templates/project-charter.md").read_text(encoding="utf-8")
        charter = re.sub(r"<!--.*?-->", "", tpl, flags=re.S)
        charter = re.sub(r"\{\{[^}]+\}\}", "value", charter)
        charter = charter.replace("status: draft\n", 'status: draft\nversion: "1.0"\n', 1)
        self.assertEqual(self.run_check(charter), ([], []))
        doc = self.root / "pmo/documents/Project charter.md"
        doc.write_text(charter, encoding="utf-8")
        p = subprocess.run(
            [sys.executable, str(REPO / "skills/pmo-docs/scripts/finish.py"), "--project", str(self.root), "--as-of", "2026-03-15", str(doc)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('version: "1.0"', doc.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
