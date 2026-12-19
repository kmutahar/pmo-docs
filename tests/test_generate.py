"""Tests for scripts/generate.py on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_generate"""
import re
import shutil
import subprocess
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(SCRIPTS))
import generate  # noqa: E402
import pmo_common as pc  # noqa: E402
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # child scripts must leave no __pycache__ either


def tool(name, project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


class TestGenerate(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def test_help(self):
        code, out, _ = tool("generate.py", self.root, "--help")
        self.assertEqual(code, 0)
        self.assertIn("usage", out.lower())

    def test_hostile_project_name_is_escaped_and_stays_one_line(self):
        cfg = self.root / "pmo/config.yaml"
        name = '"x <img src=x onerror=1> [a](javascript:alert(1))\\n---\\nstatus: finished\\n\\n## Injected\\ny"'
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("name: Acme Portal", f"name: {name}", 1), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 0, err)
        fm, body = pc.split_front_matter(out, strict=True)
        self.assertIsNotNone(fm)
        self.assertEqual(fm["type"], "decision-log")
        self.assertNotEqual(fm.get("status"), "finished")
        self.assertIn("&lt;img", out)
        self.assertNotIn("<img", body)
        self.assertNotIn("](javascript:", body)
        self.assertNotIn("\n## Injected", out)

    def test_unknown_type_exits_2(self):
        code, _, err = tool("generate.py", self.root, "no-such-type")
        self.assertEqual(code, 2)
        self.assertIn("unknown doc type", err)

    def test_entry_flag_validation_and_default_filename(self):
        # Missing --entry on a one-per-entry type exits 2
        code, _, err = tool("generate.py", self.root, "statement-of-work", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("needs --entry", err)
        # --entry on a type without entry: exits 2
        code, _, err = tool("generate.py", self.root, "decision-log", "--entry", "DEC-001", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("--entry is not used", err)
        # Wrong register id exits 2 with a clear message
        code, _, err = tool("generate.py", self.root, "statement-of-work", "--entry", "GL-001", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("needs a vendors id", err)
        # Invalid entry register in config exits 2
        cfg_file = self.root / "pmo/config.yaml"
        orig_cfg = cfg_file.read_text(encoding="utf-8")
        cfg_file.write_text(orig_cfg + "\ndoc_types:\n  statement-of-work:\n    entry: nope\n", encoding="utf-8")
        code, _, err = tool("generate.py", self.root, "statement-of-work", "--entry", "VND-001", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("unknown register", err)
        cfg_file.write_text(orig_cfg, encoding="utf-8")
        # Default filename uses "<title> <ID>.md" and records --entry in generated_with
        code, out, err = tool("generate.py", self.root, "statement-of-work", "--entry", "VND-001", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Statement of work VND-001.md"
        self.assertTrue(doc.exists(), out)
        self.assertIn('generated_with: "--entry VND-001 --as-of 2026-03-15"', doc.read_text(encoding="utf-8"))

    def test_dropped_entries_and_dates(self):
        reg = self.root / "pmo/registers"
        for name, row in (
            ("budget", "{id: B-090, item: XCANCELLED, vendor: VND-001, approved: 9, status: cancelled}"),
            ("benefits", "{id: BEN-090, title: XBENEFIT, status: dropped}"),
            ("tasks", "{id: T-090, title: XTASK, goal: GL-001, period: 2026-03, status: dropped}"),
            ("goals", "{id: GL-090, title: XGOAL, parent: GL-001, output: XOUTPUT, status: dropped}"),
            ("requirements", "{id: REQ-090, title: XREQ, acceptance: XCRIT, related_tasks: [T-001], status: dropped}"),
        ):
            with (reg / f"{name}.yaml").open("a", encoding="utf-8") as f:
                f.write(f"  - {row}\n")

        def gen(*args):
            code, out, err = tool("generate.py", self.root, *args, "--stdout")
            self.assertEqual(code, 0, err)
            return out

        for args in (("statement-of-work", "--entry", "VND-001"), ("benefits-management-plan",), ("project-charter",), ("product-description", "--entry", "GL-001")):
            out = gen(*args)
            for marker in ("XCANCELLED", "XBENEFIT", "XTASK", "XGOAL", "XOUTPUT", "XREQ", "XCRIT", "GL-090"):
                self.assertNotIn(marker, out, args)
        self.assertIn("1 of 4 tasks", gen("retrospective", "2026-03"))
        out = gen("retrospective", "--from", "2026-02-01", "--to", "2026-03-15", "--as-of", "2026-04-02")
        self.assertIn('period: "2026-03"', out)
        self.assertIn("**Period:** 2026-02-01..2026-03-15", out)
        self.assertIn("1 of 4 tasks", out)
        for args in (("change-request", "--entry", "CR-001"), ("meeting-minutes", "--entry", "MTG-001")):
            self.assertIn('last_updated: "2026-04-02"', gen(*args, "--as-of", "2026-04-02"))

    def test_type_without_generator_exits_2(self):
        code, _, err = tool("generate.py", self.root, "business-case")
        self.assertEqual(code, 2)
        self.assertIn("no generator configured", err)
        self.assertIn("references/draft.md", err)
        self.assertNotIn("generator: true", err)

    def test_subproject_names_the_file_and_filters_entries(self):
        sys.path.insert(0, str(REPO / "tests"))
        from test_where import make_per_subproject
        make_per_subproject(self.root)
        self.assertEqual(tool("generate.py", self.root, "decision-log")[0], 2)  # per_subproject needs the flag
        self.assertEqual(tool("generate.py", self.root, "decision-log", "--subproject", "ios")[0], 2)
        code, out, _ = tool("generate.py", self.root, "decision-log", "--subproject", "api", "--stdout")
        self.assertEqual(code, 0)
        self.assertIn("DEC-001", out)
        self.assertNotIn("DEC-002", out)
        code, out, _ = tool("generate.py", self.root, "decision-log", "--subproject", "web")
        self.assertEqual((code, out.strip()), (0, "wrote pmo/documents/web - Decision log.md"))

    def test_decision_log_on_acme(self):
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        code, out, err = tool("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("### DEC-001 - Use weekly releases", text)
        self.assertIn("### DEC-002 - Host on shared cloud", text)
        self.assertIn("Sam Example", text)
        self.assertNotIn("decided_by: sam", text)
        # Check summary table has 2 rows
        lines = [ln for ln in text.split("## Decisions")[0].split("## Summary")[1].splitlines() if ln.startswith("| `DEC-")]
        self.assertEqual(len(lines), 2)
        # Front matter
        self.assertIn("status: draft", text)
        self.assertIn("checks:", text)

    def test_decision_log_passes_its_checks(self):
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        code, _, _ = tool("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0)
        import structure_check
        cfg = pc.load_config(self.root)
        text = doc.read_text(encoding="utf-8")
        errs, warns = structure_check.check(self.root, cfg, text)
        self.assertEqual(errs, [])
        self.assertNotIn("{{", text)

    def test_refuses_existing_document_exits_3(self):
        doc = self.root / "pmo/documents/Decision log.md"
        before = doc.read_bytes()
        code, out, err = tool("generate.py", self.root, "decision-log")
        self.assertEqual(code, 3)
        self.assertIn("already exists", err)
        self.assertIn("--stdout", err)
        self.assertNotIn("delete", err)
        self.assertEqual(doc.read_bytes(), before)

    def test_stdout_writes_nothing(self):
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertFalse(doc.exists())
        self.assertIn("# Decision log", out)

    def test_deterministic(self):
        code1, out1, _ = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        code2, out2, _ = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code1, 0)
        self.assertEqual(code2, 0)
        self.assertEqual(out1, out2)

    def test_generated_draft_records_source_hashes(self):
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()

        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        w_code, w_out, w_err = tool("where.py", self.root, "decision-log", "--hashes")
        self.assertEqual(w_code, 0, w_err)
        where_sh = [line for line in w_out.splitlines() if line.startswith("source_hashes:")][0]
        fm_lines = [line for line in out.split("---")[1].splitlines() if line.startswith("source_hashes:")]
        self.assertEqual(len(fm_lines), 1)
        self.assertEqual(fm_lines[0], where_sh)

        code, out, err = tool("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertTrue(doc.exists())
        clean_text = re.sub(r"<!--.*?-->\n*", "", doc.read_text(encoding="utf-8")).replace("- {{question}}", "- None")
        doc.write_text(clean_text, encoding="utf-8")
        sc_code, sc_out, sc_err = tool("structure_check.py", self.root, str(doc))
        self.assertEqual(sc_code, 0, sc_out + sc_err)

        if doc.exists():
            doc.unlink()
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(cfg_file.read_text(encoding="utf-8") + "\ndoc_types:\n  decision-log:\n    generated_from: []\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        fm, _ = pc.split_front_matter(out, strict=True)
        self.assertNotIn("source_hashes", fm)
        self.assertFalse(any(line.startswith("source_hashes:") for line in out.split("---")[1].splitlines()))

    def test_generated_draft_records_quoted_settings_hashes(self):
        cfg_file = self.root / "pmo/config.yaml"
        base_cfg = cfg_file.read_text(encoding="utf-8")
        cfg_file.write_text(
            base_cfg + "\ndoc_types:\n  decision-log:\n    quoted_settings: [vocab.decision_status, project.exchange_rates]\n",
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        w_code, w_out, w_err = tool("where.py", self.root, "decision-log", "--hashes")
        self.assertEqual(w_code, 0, w_err)
        where_sh = [line for line in w_out.splitlines() if line.startswith("source_hashes:")][0]
        fm_lines = [line for line in out.split("---")[1].splitlines() if line.startswith("source_hashes:")]
        self.assertEqual(fm_lines, [where_sh])
        fm, _ = pc.split_front_matter(out, strict=True)
        self.assertEqual(set(fm["source_hashes"]), {"decisions", "vocab.decision_status", "project.exchange_rates"})

        cfg_file.write_text(
            base_cfg + "\ndoc_types:\n  decision-log:\n    generated_from: []\n    quoted_settings: [project.currency]\n",
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        w_code, w_out, w_err = tool("where.py", self.root, "decision-log", "--hashes")
        self.assertEqual(w_code, 0, w_err)
        where_sh = [line for line in w_out.splitlines() if line.startswith("source_hashes:")][0]
        fm_lines = [line for line in out.split("---")[1].splitlines() if line.startswith("source_hashes:")]
        self.assertEqual(fm_lines, [where_sh])
        fm, _ = pc.split_front_matter(out, strict=True)
        self.assertEqual(set(fm["source_hashes"]), {"project.currency"})

    def test_invalid_register_exits_1_and_writes_nothing(self):
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        dec_file = self.root / "pmo/registers/decisions.yaml"
        dec_file.write_text("decisions:\n  - {id: DEC-001, title: a}\n  - {id: DEC-001, title: b}\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log")
        self.assertEqual(code, 1)
        self.assertIn("duplicate id", err)
        self.assertFalse(doc.exists())

    def test_missing_section_exits_2(self):
        tpl_dir = self.root / "pmo/templates"
        tpl_dir.mkdir(parents=True, exist_ok=True)
        orig = (REPO / "skills/pmo-docs/assets/templates/decision-log.md").read_text(encoding="utf-8")
        modified = orig.replace("## Summary", "## Overview")
        (tpl_dir / "decision-log.md").write_text(modified, encoding="utf-8")
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        code, out, err = tool("generate.py", self.root, "decision-log")
        self.assertEqual(code, 2)
        self.assertIn("Summary", err)
        self.assertIn("generator: null", err)

    def test_missing_slot_exits_2(self):
        tpl_dir = self.root / "pmo/templates"
        tpl_dir.mkdir(parents=True, exist_ok=True)
        orig = (REPO / "skills/pmo-docs/assets/templates/team-checklist.md").read_text(encoding="utf-8")
        modified = orig.replace("## {{team}} - {{lead}}", "## Teams")
        (tpl_dir / "team-checklist.md").write_text(modified, encoding="utf-8")
        code, _, err = tool("generate.py", self.root, "team-checklist", "2026-03", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("template missing section `{{team}} - {{lead}}`", err)
        self.assertIn("generator: null", err)

    def test_scope_wbs_override_without_the_tree_sections_still_generates(self):
        tpl_dir = self.root / "pmo/templates"
        tpl_dir.mkdir(parents=True, exist_ok=True)
        orig = (REPO / "skills/pmo-docs/assets/templates/scope-wbs.md").read_text(encoding="utf-8")
        old = re.sub(r"## WBS tree\n.*?(?=## Assumptions)", "", orig, flags=re.S)  # a template_version 1 override
        self.assertNotIn("## WBS dictionary", old)
        (tpl_dir / "scope-wbs.md").write_text(old, encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "scope-wbs", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## Work breakdown", out)
        self.assertIn("no `## WBS tree` section", err)

    def test_generator_null_in_project_config_exits_2(self):
        cfg_file = self.root / "pmo/config.yaml"
        cfg_text = cfg_file.read_text(encoding="utf-8")
        cfg_file.write_text(cfg_text + "\ndoc_types:\n  decision-log:\n    generator: null\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log")
        self.assertEqual(code, 2)
        self.assertIn("no generator configured", err)

    def test_team_checklist_on_acme(self):
        # Add a task with no team in temp copy
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_text = tasks_file.read_text(encoding="utf-8")
        tasks_file.write_text(tasks_text + "  - {id: T-099, title: Orphan task, status: not-started, due: 2026-03-20, period: 2026-03}\n", encoding="utf-8")

        code, out, err = tool("generate.py", self.root, "team-checklist", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)

        # Team blocks in team order
        self.assertIn("## Platform - Alice Example", out)
        self.assertIn("## Web - Bob Example", out)
        self.assertLess(out.index("## Platform - Alice Example"), out.index("## Web - Bob Example"))

        # Groups under Platform
        self.assertIn("**docs**", out)
        self.assertIn("**infra**", out)

        # T-003 line starts with - [x]
        self.assertTrue(re.search(r"-\s*\[x\].*`T-003`", out))

        # Check unknown team appears under ## No team - not set
        self.assertIn("## No team - not set", out)
        self.assertGreater(out.index("`T-099`"), out.index("## No team - not set"))

        # Verify progress counts match Acme's march tasks from register
        cfg = pc.load_config(self.root)
        march_tasks = [t for t in pc.load_register(self.root, cfg, "tasks") if t.get("period") == "2026-03"]
        task_closed = pc.statuses(cfg, "tasks", "closed")
        done = sum(1 for t in march_tasks if t.get("status") in task_closed)
        total = len(march_tasks)
        pct = round(100 * done / total)
        self.assertIn(f"**Progress:** {done}/{total} done ({pct}%)", out)
        self.assertIn("# Team checklist - March 2026", out)

    def test_percent_shows_one_decimal_below_ten(self):
        self.assertEqual(generate.percent(1, 36), "2.8")
        self.assertEqual(generate.percent(1, 20), "5.0")
        self.assertEqual(generate.percent(1, 10), "10")
        self.assertEqual(generate.percent(2, 3), "67")
        self.assertEqual(generate.percent(0, 5), "0")
        self.assertEqual(generate.percent(0, 0), "0")

    def test_team_checklist_week_counts_only_the_week(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(tasks_file.read_text(encoding="utf-8")
                              + "  - {id: T-090, title: In week, status: not-started, due: 2026-03-12}\n"
                              + "  - {id: T-091, title: Later in month, status: not-started, due: 2026-03-30}\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "team-checklist", "--week", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`T-090`", out)
        self.assertNotIn("`T-091`", out)

    def test_names_with_quotes_keep_the_front_matter_valid(self):
        cfg_path = self.root / "pmo/config.yaml"
        cfg_path.write_text(cfg_path.read_text(encoding="utf-8").replace("name: Acme Portal", "name: 'Acme \"Portal\" \\ Co'"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 0, err)
        fm, _ = pc.split_front_matter(out, strict=True)
        self.assertEqual(fm["project"], 'Acme "Portal" \\ Co')

    def test_empty_open_questions_written_as_none(self):
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertTrue(out.endswith("## Open questions\n- None\n"), repr(out[-40:]))
        self.assertNotIn("- {{question}}", out)

    def test_bad_register_config_exits_2(self):
        cfg_path = self.root / "pmo/config.yaml"
        cfg_path.write_text(cfg_path.read_text(encoding="utf-8") + "registers:\n  tasks:\n    blocked: [stuck]\n", encoding="utf-8")
        code, _, err = tool("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("ERROR config", err)
        self.assertNotIn("Traceback", err)

    def test_project_plan_on_acme(self):
        risks_file = self.root / "pmo/registers/risks.yaml"
        risks_text = risks_file.read_text(encoding="utf-8")
        risks_file.write_text(risks_text + "  - {id: R-099, title: Fake closed risk, probability: low, impact: low, owner: sam, mitigation: none, status: closed, origin: stated, raised: 2026-02-10, closed: 2026-03-01}\n", encoding="utf-8")

        code, out, err = tool("generate.py", self.root, "project-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)

        # Team table has the three roster names
        self.assertIn("Sam Example", out)
        self.assertIn("Alice Example", out)
        self.assertIn("Bob Example", out)

        # Every Acme goal appears as a ### block
        self.assertIn("### GL-001 - Launch portal beta", out)
        self.assertIn("### GL-002 - Publish user guide", out)

        # Open risks only
        self.assertIn("R-001", out)
        self.assertIn("Vendor delay", out)
        self.assertNotIn("R-002", out)
        self.assertNotIn("R-099", out)

        # The change-log row comes from an approved change
        self.assertIn("Drop the export page", out)
        self.assertIn("2026-02-22", out)
        self.assertNotIn("Add dark mode", out)

    def test_project_plan_notes_missing_due(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        text = tasks_file.read_text(encoding="utf-8").replace("due: 2026-03-10", "due: null")
        tasks_file.write_text(text, encoding="utf-8")

        code, out, err = tool("generate.py", self.root, "project-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("1 open tasks have no due date", err)

    def test_project_plan_marks_tasks_blocked_by_open_depends_on_and_dependency(self):
        # Add a chain T-005 -> T-002 -> T-001 and verify T-004 waits on open D-002; closing T-001 clears T-002's mark.
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(
            tasks_file.read_text(encoding="utf-8")
            + '  - {id: T-005, title: Style login form, team: web, group: ui, priority: low, depends_on: [T-002], owner: bob, status: not-started, due: 2026-03-28, period: 2026-03, notes: ""}\n',
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "project-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("- Set up staging server `T-001`\n", out)
        self.assertIn("- Design login page `T-002` (blocked by `T-001`)", out)
        self.assertIn("- Style login form `T-005` (blocked by `T-002`)", out)
        self.assertIn("- Pick a payment vendor `T-004` (blocked by `D-002`)", out)

        # Closing T-001 removes T-002's blocked mark while T-005 still waits on open T-002
        tasks_file.write_text(
            tasks_file.read_text(encoding="utf-8").replace("id: T-001, title: Set up staging server, team: platform, group: infra, priority: high, goal: GL-001, owner: alice, status: in-progress", "id: T-001, title: Set up staging server, team: platform, group: infra, priority: high, goal: GL-001, owner: alice, status: done"),
            encoding="utf-8",
        )
        code2, out2, err2 = tool("generate.py", self.root, "project-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code2, 0, err2)
        self.assertIn("- Design login page `T-002`\n", out2)
        self.assertIn("- Style login form `T-005` (blocked by `T-002`)", out2)

    def test_status_report_progress_by_sub_project_only_when_tagged(self):
        args = ("status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        out = tool("generate.py", self.root, *args)[1]
        self.assertNotIn("Progress by sub-project", out)
        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(cfg_file.read_text(encoding="utf-8")
                            + "\nsubprojects:\n  api: {}\n  web: {}\nregisters:\n  tasks:\n    fields: [id, title, team, group, priority, goal, parent, depends_on, dependency, owner, status, start, due, done_on, period, notes, origin, tests, subproject]\n    enums: {subproject: subprojects}\n",
                            encoding="utf-8")
        self.assertNotIn("Progress by sub-project", tool("generate.py", self.root, *args)[1])  # configured, but no task is tagged
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(tasks_file.read_text(encoding="utf-8").replace("{id: T-003,", "{id: T-003, subproject: api,").replace("{id: T-004,", "{id: T-004, subproject: web,"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, *args)
        self.assertEqual(code, 0, err)
        self.assertRegex(out, r"## Progress by sub-project\n\n\| Sub-project \| Tasks \| Done \| Blocked \|\n\|---\|---\|---\|---\|\n\| api \| 1 \| 1 \| 0 \|\n\| web \| 1 \| 0 \| 1 \|\n\| not set \|")
        self.assertLess(out.index("## Progress by team"), out.index("## Progress by sub-project"))
        self.assertLess(out.index("## Progress by sub-project"), out.index("## Completed since last report"))

    def test_status_report_month_on_acme(self):
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)

        # Overall is red with T-001 in reason
        self.assertRegex(out, r"\*\*Overall:\*\* red - top-priority task T-001 is overdue")

        # Priority table has rows high, medium, low in that order
        idx_high = out.index("| high |")
        idx_med = out.index("| medium |")
        idx_low = out.index("| low |")
        self.assertTrue(idx_high < idx_med < idx_low)

        # Blocked count for medium is 1 (T-004)
        self.assertRegex(out, r"\|\s*medium\s*\|\s*0\s*/\s*2\s*\|\s*0\s*\|\s*1\s*\|\s*amber\s*\|\s*\{\{comment\}\}\s*\|")

        # {{comment}}, {{changes}}, {{delta}} remain
        self.assertIn("{{comment}}", out)
        self.assertIn("{{changes}}", out)
        self.assertIn("{{delta}}", out)

        # Notes on data has the RAG line
        self.assertIn("- RAG rule: weekly-status; overdue measured at 2026-03-15; registers read on 2026-03-15.", out)

    def test_status_report_uses_configured_rag_thresholds(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(tasks_file.read_text(encoding="utf-8").replace("priority: high,", "priority: medium,", 1), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Overall:** amber - task T-001 is overdue", out)

        cfg_file = self.root / "pmo/config.yaml"
        cfg_file.write_text(cfg_file.read_text(encoding="utf-8").replace("project:\n", "project:\n  rag_red_task_count: 2\n", 1), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Overall:** red - 2 or more tasks are blocked or overdue (T-001, T-004)", out)

    def test_status_report_risks_and_issues_without_a_snapshot(self):
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        section = out[out.index("## Risks and issues: changes since last report"):out.index("## Milestones")]
        self.assertIn("No snapshot yet: every open risk and issue is listed.", section)
        self.assertIn("- Vendor delay `R-001` - open", section)
        self.assertIn("- Slow search `I-002` - in-progress", section)
        self.assertNotIn("R-002", section)  # closed
        self.assertNotIn("I-004", section)  # resolved

    def test_status_report_risks_and_issues_since_a_snapshot(self):
        tool("snapshot.py", self.root, "--as-of", "2026-03-01")
        risks = self.root / "pmo/registers/risks.yaml"
        risks.write_text(risks.read_text(encoding="utf-8").replace("status: open, origin: stated, raised: 2026-02-10", "status: closed, origin: stated, raised: 2026-02-10", 1), encoding="utf-8")
        issues = self.root / "pmo/registers/issues.yaml"
        issues.write_text(issues.read_text(encoding="utf-8") + "  - {id: I-009, title: Broken link, severity: low, owner: bob, status: open, origin: stated, raised: 2026-03-10}\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        section = out[out.index("## Risks and issues: changes since last report"):out.index("## Milestones")]
        self.assertIn("- Vendor delay `R-001` - closed (open->closed)", section)
        self.assertIn("- Broken link `I-009` - added, open", section)
        self.assertNotIn("No snapshot", section)
        self.assertNotIn("I-002", section)  # unchanged

    def test_status_report_risks_and_issues_no_changes(self):
        tool("snapshot.py", self.root, "--as-of", "2026-03-01")
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("- No risks or issues added, closed or changed since 2026-03-01.", out)

    def test_status_report_risks_and_issues_removed_since_snapshot(self):
        tool("snapshot.py", self.root, "--as-of", "2026-03-01")
        risks = self.root / "pmo/registers/risks.yaml"
        lines = [ln for ln in risks.read_text(encoding="utf-8").splitlines(keepends=True) if "R-001" not in ln]
        risks.write_text("".join(lines), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        section = out[out.index("## Risks and issues: changes since last report"):out.index("## Milestones")]
        self.assertIn("- not recorded `R-001` - removed from the register", section)

    def test_status_report_week(self):
        code, out, err = tool("generate.py", self.root, "status-report", "2026-W11", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("Tasks counted: period 2026-03;", out)

    def test_status_report_week_crossing_months(self):
        # 2026-W09 runs Mon 23 Feb to Sun 1 Mar: 6 of its 7 days are February, so it counts February
        code, out, err = tool("generate.py", self.root, "status-report", "2026-W09", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("Tasks counted: period 2026-02;", out)

    def test_status_report_refuses_existing(self):
        code, out, err = tool("generate.py", self.root, "status-report", "2026-03")
        self.assertEqual(code, 3)
        self.assertIn("already exists", err)

    def _assert_generated_draft_placeholders(self, args, expected_placeholders):
        import structure_check
        cfg = pc.load_config(self.root)
        code, out, err = tool("generate.py", self.root, *args, "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        errs, warns = structure_check.check(self.root, cfg, out)
        want = ["unreplaced {{placeholder}} left in text"] if expected_placeholders else []
        self.assertEqual(errs, want, f"{args[0]} unexpected errors: {errs}")
        found = set(re.findall(r"\{\{(.*?)\}\}", structure_check.strip_fences(out)))
        self.assertEqual(found, expected_placeholders, f"{args[0]} placeholders mismatch")

    def test_both_pass_structure_check_except_placeholders(self):
        self._assert_generated_draft_placeholders(("project-plan",), {"item", "target"})
        self._assert_generated_draft_placeholders(
            ("status-report", "2026-03"),
            {
                "3 sentences at most: what moved, what did not, what is next",
                "changes",
                "comment",
                "delta",
                "id",
                "task",
            },
        )

    def test_team_checklist_passes_structure_check_except_placeholders(self):
        self._assert_generated_draft_placeholders(("team-checklist", "2026-03"), set())

    def test_scope_wbs_groups_tasks_by_area(self):
        self._assert_generated_draft_placeholders(("scope-wbs",), {"deliverable", "exclusion", "assumption"})
        code, out, _ = tool("generate.py", self.root, "scope-wbs", "--stdout")
        self.assertIn("| not set | ui | Design login page; Pick a payment vendor | Bob Example | not set | `T-002`, `T-004`, `REQ-001` |", out)
        self.assertIn("| not set | docs | Write API outline | Alice Example | not set | `T-003` |", out)

    def test_scope_wbs_orders_by_wbs_when_present(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(
            "tasks:\n"
            '  - {id: T-001, title: Second deliverable, wbs: "2.1", team: platform, group: zeta, priority: low, owner: alice, status: not-started, period: 2026-03}\n'
            '  - {id: T-002, title: First part, wbs: "1.1", team: web, group: alpha, priority: high, owner: bob, status: not-started, period: 2026-03}\n'
            '  - {id: T-003, title: Second part, wbs: "1.2", team: web, group: alpha, priority: medium, owner: bob, status: not-started, period: 2026-03}\n',
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "scope-wbs", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("| 1 | alpha | 1.1 First part; 1.2 Second part | Bob Example | not set | `T-002`, `T-003`, `REQ-001` |", out)
        self.assertIn("| 2.1 | zeta | 2.1 Second deliverable | Alice Example | not set | `T-001` |", out)
        self.assertLess(out.index("| 1 | alpha |"), out.index("| 2.1 | zeta |"))

    def _scope_tree(self, tasks=None, goals=None):
        """(tree lines, dictionary rows, stderr) of scope-wbs; tasks and goals replace the Acme register text when given."""
        if tasks is not None or goals is not None:
            for f in (self.root / "pmo/registers").glob("*.yaml"):  # other registers would point at ids that are gone
                if f.stem != "roster":
                    f.write_text("", encoding="utf-8")
        for name, text in (("tasks", tasks), ("goals", goals)):
            if text:
                (self.root / f"pmo/registers/{name}.yaml").write_text(f"{name}:\n{text}", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "scope-wbs", "--stdout")
        self.assertEqual(code, 0, err)
        tree = out.split("## WBS tree")[1].split("## WBS dictionary")[0]
        dictionary = out.split("## WBS dictionary")[1].split("## Scope changes")[0]
        return [ln for ln in tree.splitlines() if ln.startswith(" ") or ln.startswith("- ")], [ln for ln in dictionary.splitlines() if ln.startswith("| ")][1:], err

    def test_scope_wbs_tree_and_dictionary_on_acme(self):
        tree, rows, _ = self._scope_tree()
        self.assertEqual(tree, [
            "- 1 Launch portal beta (GL-001)",
            "  - 1.1 Set up staging server (T-001)",
            "    - 1.1.1 Design login page (T-002)",
            "- 2 Publish user guide (GL-002)",
            "  - 2.1 Write API outline (T-003)",
            "- 3 No goal",
            "  - 3.1 Pick a payment vendor (T-004)",
        ])
        self.assertEqual(rows, [
            "| 1 | Launch portal beta | Beta site | Ten users sign in | Alice Example |",
            "| 2 | Publish user guide | Guide | Guide reviewed | Bob Example |",
        ])

    def test_scope_wbs_typed_wbs_wins_and_computed_numbers_skip_it(self):
        goals = (
            '  - {id: GL-001, title: One, wbs: "4", owner: alice, status: not-started}\n'
            '  - {id: GL-002, title: Two, status: not-started}\n'
            '  - {id: GL-003, title: Three, status: not-started}\n'
        )
        tasks = (
            '  - {id: T-001, title: Typed child, goal: GL-001, wbs: "4.2", status: not-started}\n'
            '  - {id: T-002, title: Computed child, goal: GL-001, status: not-started}\n'
            '  - {id: T-003, title: Strays, goal: GL-001, wbs: "9.1", status: not-started}\n'
        )
        tree, rows, err = self._scope_tree(tasks, goals)
        self.assertEqual(tree, [
            "- 2 Two (GL-002)",
            "- 3 Three (GL-003)",
            "- 4 One (GL-001)",
            "  - 4.2 Typed child (T-001)",
            "  - 4.3 Computed child (T-002)",  # its position, 4.2, is taken by a typed wbs
            "  - 9.1 Strays (T-003)",
        ])
        self.assertEqual(rows[2], "| 4 | One | not set | not set | Alice Example |")
        self.assertIn("note: WBS tree: T-003 has wbs 9.1, which does not start with its parent's number 4", err)
        self.assertNotIn("T-001 has wbs", err)

    def test_scope_wbs_siblings_follow_the_typed_numbers(self):
        tasks = (
            '  - {id: T-001, title: Later, goal: GL-001, wbs: "1.2", status: not-started}\n'
            '  - {id: T-002, title: Earlier, goal: GL-001, wbs: "1.1", status: not-started}\n'
            '  - {id: T-003, title: Tenth, goal: GL-001, wbs: "1.10", status: not-started}\n'
            '  - {id: T-004, title: Ninth, goal: GL-001, wbs: "1.9", status: not-started}\n'
        )
        tree, _, _ = self._scope_tree(tasks, '  - {id: GL-001, title: One, status: not-started}\n')
        self.assertEqual([ln.split()[1] for ln in tree[1:]], ["1.1", "1.2", "1.9", "1.10"])  # a number order, not id or text order

    def test_scope_wbs_dropped_parent_moves_its_children_up_to_the_goal(self):
        tasks = (
            '  - {id: T-001, title: Gone, goal: GL-001, status: dropped}\n'
            '  - {id: T-002, title: Kept child, goal: GL-001, parent: T-001, status: not-started}\n'
            '  - {id: T-003, title: Other goal child, goal: GL-002, parent: T-002, status: not-started}\n'
        )
        goals = '  - {id: GL-001, title: One, status: not-started}\n  - {id: GL-002, title: Two, status: dropped}\n'
        tree, rows, _ = self._scope_tree(tasks, goals)
        self.assertEqual(tree, ["- 1 One (GL-001)", "  - 1.1 Kept child (T-002)", "    - 1.1.1 Other goal child (T-003)"])  # a subtask follows its parent, not its goal
        self.assertEqual(len(rows), 1)

    def test_scope_wbs_without_goals_or_tasks_has_empty_tree(self):
        tree, rows, _ = self._scope_tree("", "")
        self.assertEqual((tree, rows), (["- None"], ["| None |  |  |  |  |"]))

    def test_scope_wbs_structure_check_needs_a_dictionary_row_per_goal(self):
        import structure_check
        cfg = pc.load_config(self.root)
        _, out, _ = tool("generate.py", self.root, "scope-wbs", "--stdout")
        self.assertNotIn("WBS dictionary", " ".join(structure_check.check(self.root, cfg, out)[0]))
        errs, _ = structure_check.check(self.root, cfg, out.replace("| 2 | Publish user guide | Guide | Guide reviewed | Bob Example |\n", ""))
        self.assertIn("`WBS dictionary` has no row for `2` (listed in `WBS tree`)", errs)

    def test_work_order_lists_open_tasks_by_person_then_due_date(self):
        self._assert_generated_draft_placeholders(("work-order",), {"title", "purpose", "scope item", "criterion", "budget and constraints"})
        code, out, _ = tool("generate.py", self.root, "work-order", "--as-of", "2026-03-15", "--stdout")
        self.assertIn("**Assigned to:** Alice Example, Bob Example", out)
        self.assertIn("**Due:** 2026-04-01", out)
        self.assertLess(out.index("`T-001`"), out.index("`T-002`"))  # grouped by person in roster order
        self.assertLess(out.index("`T-002`"), out.index("`T-004`"))  # then by due date
        self.assertNotIn("`T-003`", out)  # done, so not open

    def test_work_order_task_flag_keeps_only_the_named_tasks(self):
        code, out, err = tool("generate.py", self.root, "work-order", "--as-of", "2026-03-15", "--stdout", "--task", "T-002")
        self.assertEqual(code, 0, err)
        self.assertIn("`T-002`", out)
        self.assertNotIn("`T-001`", out)
        self.assertNotIn("`T-004`", out)

    def test_work_order_unknown_task_exits_2_and_a_closed_one_is_noted(self):
        code, out, err = tool("generate.py", self.root, "work-order", "--stdout", "--task", "T-002", "--task", "T-999")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("unknown task 'T-999'", err)
        code, out, err = tool("generate.py", self.root, "work-order", "--stdout", "--task", "T-003")
        self.assertEqual(code, 0, err)
        self.assertIn("note: task T-003 is done, so it is left out", err)

    def test_work_order_title_flag_names_the_file(self):
        code, out, err = tool("generate.py", self.root, "work-order", "--as-of", "2026-03-15", "--title", "Work order - Login", "--task", "T-002")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / "pmo/documents/Work order - Login.md").is_file())

    def test_weekly_status_counts_a_done_task_with_no_period_or_due(self):
        f = self.root / "pmo/registers/tasks.yaml"
        f.write_text(f.read_text(encoding="utf-8") + "  - {id: T-099, title: Logo, team: platform, priority: low, owner: alice, status: done, done_on: 2026-03-12}\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "status-report", "--week", "--as-of", "2026-03-12", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotIn("no period or due date", err + out)

    def test_work_order_sorts_by_priority_then_due_date(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_file.write_text(
            "tasks:\n"
            "  - {id: T-001, title: Low early, team: platform, priority: low, owner: alice, status: not-started, due: 2026-03-01, period: 2026-03}\n"
            "  - {id: T-002, title: High late, team: platform, priority: high, owner: alice, status: not-started, due: 2026-03-20, period: 2026-03}\n"
            "  - {id: T-003, title: High early, team: platform, priority: high, owner: alice, status: not-started, due: 2026-03-10, period: 2026-03}\n",
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "work-order", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertLess(out.index("`T-003`"), out.index("`T-002`"))  # both high: earlier due first
        self.assertLess(out.index("`T-002`"), out.index("`T-001`"))  # high before low even with later due

    def test_delivery_report_counts_and_carries_over(self):
        self._assert_generated_draft_placeholders(
            ("delivery-report", "2026-03"),
            {"id", "output", "lead", "delivered", "acceptance_met", "evidence", "title", "status", "item", "reason", "plan"})
        code, out, _ = tool("generate.py", self.root, "delivery-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertIn("**Planned:** 4 tasks - **Delivered:** 1 (25%) - **Dropped:** 0 - **Carried over:** 3", out)
        self.assertIn("- Write API outline `T-003` - Alice Example - 2026-03-05", out)
        self.assertIn("| M-001 | Staging ready | 2026-03-20 | in-progress |", out)
        self.assertIn("- Pick a payment vendor `T-004`", out.split("## Carried to next period")[1])

    def test_defect_gap_report_lists_failed_tests_issues_and_gaps(self):
        self._assert_generated_draft_placeholders(
            ("defect-gap-report", "2026-03"),
            {"At most three sentences summarizing quality state, critical defects, and release readiness.", "recommendation naming an ID"})
        code, out, _ = tool("generate.py", self.root, "defect-gap-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertIn("**Failed tests:** 1 - **Open issues:** 3 - **Requirements without a passing test:** 2", out)
        self.assertIn("| TST-002 | Login with valid credentials | REQ-001 | I-003 | high | Bob Example |", out)
        self.assertLess(out.index("| I-003 |"), out.index("| I-001 |"))  # most severe first
        self.assertNotIn("| I-004 |", out)  # resolved
        self.assertIn("| REQ-001 | Users can log in | high | test failed |", out)
        self.assertIn("| REQ-002 | Pages load fast | medium | no test |", out)

    def test_defect_gap_report_no_linked_issue_note_and_test_not_run_gap(self):
        tests_file = self.root / "pmo/registers/tests.yaml"
        text = tests_file.read_text(encoding="utf-8").replace("issue: I-003", "issue: null")
        text += '  - {id: TST-003, title: Page load speed check, kind: acceptance, requirement: REQ-002, task: null, issue: null, expected: Under 2s, status: planned, run_on: null, owner: alice, evidence: "", notes: "", origin: stated}\n'
        tests_file.write_text(text, encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "defect-gap-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: failed test TST-002 has no linked issue", err)
        self.assertIn("| TST-002 | Login with valid credentials | REQ-001 | not set | not set | Bob Example |", out)
        self.assertIn("| REQ-002 | Pages load fast | medium | test not run |", out)

    def test_defect_gap_report_accepts_a_list_valued_issue_ref(self):
        tests_file = self.root / "pmo/registers/tests.yaml"
        tests_file.write_text(tests_file.read_text(encoding="utf-8").replace("issue: I-003", "issue: [I-003, I-001]"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "defect-gap-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotIn("has no linked issue", err)
        self.assertIn("| TST-002 | Login with valid credentials | REQ-001 |", out)

    def test_non_english_draft_language_exits_2(self):
        cfg_path = self.root / "pmo/config.yaml"
        base = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_path.read_text(encoding="utf-8"))
        cfg_path.write_text(base + "\nlanguages:\n  draft: xx\n  xx: {label: XX, dir: rtl}\n", encoding="utf-8")
        doc = self.root / "pmo/documents/Decision log.md"
        if doc.exists():
            doc.unlink()
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("generator: null", err)
        self.assertFalse(doc.exists())

    def test_english_with_translations_still_generates(self):
        cfg_path = self.root / "pmo/config.yaml"
        base = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_path.read_text(encoding="utf-8"))
        cfg_path.write_text(base + "\nlanguages:\n  draft: en\n  translations: [xx]\n  en: {label: EN, dir: ltr}\n  xx: {label: XX, dir: rtl}\n", encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "decision-log", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("Decision log", out)

    def test_generated_with_and_check_in_sync_and_diff(self):
        doc = self.root / "pmo/documents/Decision log.md"
        doc.unlink()
        code, out, err = tool("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        content = doc.read_text(encoding="utf-8")
        self.assertIn('generated_with: "--as-of 2026-03-15"', content)

        # In sync right after generating, writes nothing
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, err)
        self.assertIn("in sync:", out)
        self.assertEqual(doc.read_text(encoding="utf-8"), content)

        # structure_check and finish accept generated_with; --check stays 0 after finish strips comments
        code, out, err = tool("finish.py", self.root, "--as-of", "2026-03-15", str(doc))
        self.assertEqual(code, 0, out + err)
        finished_content = doc.read_text(encoding="utf-8")
        self.assertIn('generated_with: "--as-of 2026-03-15"', finished_content)
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

        # Changing a register makes --check exit 1 and name the section without writing
        dec = self.root / "pmo/registers/decisions.yaml"
        dec.write_text(dec.read_text(encoding="utf-8").replace("Use weekly releases", "Use biweekly releases"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 1, err)
        self.assertIn("Decisions", out)
        self.assertEqual(doc.read_text(encoding="utf-8"), finished_content)

    def test_generated_with_records_stage_flags_and_ignores_prose_edits(self):
        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        rel = out.strip().removeprefix("wrote ")
        doc = self.root / rel
        content = doc.read_text(encoding="utf-8")
        self.assertIn('generated_with: "--milestone M-002 --as-of 2026-03-15"', content)

        # Editing a non-generated section does not fail --check
        doc.write_text(content.replace("{{goal}}", "Ship staging cleanly"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

    def test_check_accepts_filled_placeholders_but_not_register_changes(self):
        code, out, err = tool("generate.py", self.root, "status-report", "--week", "--as-of", "2026-03-11")
        self.assertEqual(code, 0, err)
        doc = self.root / out.strip().removeprefix("wrote ")
        head, body = doc.read_text(encoding="utf-8").split("\n---\n", 1)
        parts = re.split(r"(<!--.*?-->)", body, flags=re.S)
        body = "".join(p if p.startswith("<!--") else re.sub(r"\{\{[^{}\n]*\}\}", r"waiting \\| on API", p) for p in parts)
        doc.write_text(head + "\n---\n" + body, encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 0, out + err)

        # A changed cell next to a filled one is still reported
        changed = re.sub(r"(?m)^\| high \| \d+ / \d+ \|", "| high | 9 / 9 |", doc.read_text(encoding="utf-8"))
        self.assertNotEqual(changed, doc.read_text(encoding="utf-8"))
        doc.write_text(changed, encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 1, out + err)
        self.assertIn("Progress by priority", out)

    def test_check_reports_an_edited_slot_section(self):
        code, _, err = tool("generate.py", self.root, "team-checklist", "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03 - Team checklist.md"
        doc.write_text(doc.read_text(encoding="utf-8").replace("`T-001`", "`T-999`"), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 1, out + err)

    def test_check_without_generated_with_exits_2(self):
        doc = self.root / "pmo/documents/Decision log.md"
        before = doc.read_text(encoding="utf-8")
        code, _, err = tool("generate.py", self.root, "--check", str(doc))
        self.assertEqual(code, 2)
        self.assertIn("generated_with", err)
        self.assertIn("--as-of", err)
        self.assertEqual(doc.read_text(encoding="utf-8"), before)

    def test_check_on_translation_exits_2(self):
        doc = self.root / "pmo/documents/Decision log.md"
        doc.unlink()
        code, _, err = tool("generate.py", self.root, "decision-log", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        tr = self.root / "pmo/documents/Decision log.ar.md"
        tr_text = doc.read_text(encoding="utf-8").replace(
            "status: draft\n",
            "status: draft\nlang: ar\ndir: rtl\ntranslation_of: \"Decision log.md\"\n",
            1,
        )
        tr.write_text(tr_text, encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "--check", str(tr))
        self.assertEqual(code, 2, out + err)
        self.assertIn("translation", err)
        self.assertIn("parity_check.py", err)
        self.assertEqual(tr.read_text(encoding="utf-8"), tr_text)

    def test_scope_wbs_lists_agreed_scope_changes_en_and_ar(self):
        code, out, err = tool("generate.py", self.root, "scope-wbs", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        sec = out.split("## Scope changes")[1].split("## Assumptions")[0]
        self.assertIn("CR-002", sec)
        self.assertIn("Drop the export page", sec)
        self.assertNotIn("CR-001", sec)  # proposed, not yet agreed

        # Empty changes register renders a None row
        (self.root / "pmo/registers/changes.yaml").write_text("changes: []\n", encoding="utf-8")
        code, empty_out, err = tool("generate.py", self.root, "scope-wbs", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("| None |", empty_out.split("## Scope changes")[1].split("## Assumptions")[0])

        # Arabic draft localizes the heading and status
        cfg_p = self.root / "pmo/config.yaml"
        cfg_p.write_text(cfg_p.read_text(encoding="utf-8").split("languages:")[0] + "languages:\n  draft: ar\n", encoding="utf-8")
        code, ar, err = tool("generate.py", self.root, "scope-wbs", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## تغييرات النطاق", ar)


if __name__ == "__main__":
    unittest.main()
