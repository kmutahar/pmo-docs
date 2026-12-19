"""Tests for the stage-plan generator and template on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_stage_plan"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(SCRIPTS))
import pmo_common as pc  # noqa: E402
import structure_check  # noqa: E402
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # child scripts must leave no __pycache__ either


def tool(name, project, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / name), "--project", str(project), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def section_body(doc, heading):
    marker = f"## {heading}\n"
    start = doc.index(marker) + len(marker)
    rest = doc[start:]
    m = re.search(r"^## ", rest, flags=re.M)
    return rest[:m.start()] if m else rest


class TestStagePlan(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.reg = self.root / "pmo/registers"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def test_milestone_window_on_acme_copy(self):
        ms_file = self.reg / "milestones.yaml"
        ms_text = ms_file.read_text(encoding="utf-8")
        ms_file.write_text(
            ms_text.replace("period: 2026-03, due: 2026-03-20", "period: 2026-03, start: 2026-03-01, due: 2026-03-26"),
            encoding="utf-8",
        )

        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-001", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        self.assertIn("**Stage dates:** 2026-03-01 to 2026-03-26", out)
        self.assertIn("**End milestone:** `M-001` Staging ready", out)

        deliverables = section_body(out, "Deliverables")
        self.assertIn("| `GL-001` | Launch portal beta | Beta site | Ten users sign in | Alice Example | 2026-04-30 |", deliverables)
        self.assertNotIn("GL-002", deliverables)

        milestones = section_body(out, "Milestones")
        self.assertIn("| `M-001` | Staging ready | 2026-03-01 | 2026-03-26 | Alice Example | Staging passes smoke tests | in-progress |", milestones)
        self.assertNotIn("M-002", milestones)

        tasks = section_body(out, "Tasks")
        self.assertIn("| `T-001` | Set up staging server | `GL-001` | Alice Example | not set | 2026-03-10 | high | in-progress |", tasks)
        self.assertIn("| `T-002` | Design login page | `GL-001` | Bob Example | 2026-03-18 | 2026-03-25 | medium | not-started |", tasks)
        self.assertLess(tasks.index("`T-001`"), tasks.index("`T-002`"))
        self.assertNotIn("T-003", tasks)
        self.assertNotIn("T-004", tasks)

        cap = section_body(out, "Team and capacity")
        self.assertIn("| Alice Example | Platform lead | 2026-03 | 20 | 2 | 18 | 1 |", cap)
        self.assertIn("| Bob Example | Web lead | 2026-03 | 20 | 0 | 20 | 1 |", cap)
        self.assertNotIn("Sam Example", cap)

        budget = section_body(out, "Budget")
        self.assertIn("Amounts in USD.", budget)
        self.assertIn("| `B-001` | Hosting | opex | 2026-03 | 150 | 120 | not provided | 120 |", budget)
        self.assertNotIn("B-002", budget)
        self.assertNotIn("B-003", budget)

        tests = section_body(out, "Tests")
        self.assertIn("| `TST-002` | Login with valid credentials | `T-002` | acceptance | failed | Bob Example |", tests)
        self.assertNotIn("TST-001", tests)

    def test_milestone_without_start_requires_from_and_accepts_from(self):
        code, _, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-001", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("--from YYYY-MM-DD", err)

        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-001", "--from", "2026-03-01", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Stage dates:** 2026-03-01 to 2026-03-20", out)
        self.assertIn("**End milestone:** `M-001` Staging ready", out)
        tasks = section_body(out, "Tasks")
        self.assertIn("`T-001`", tasks)
        self.assertNotIn("`T-002`", tasks)
        self.assertNotIn("`T-003`", tasks)
        cap = section_body(out, "Team and capacity")
        self.assertIn("| Alice Example | Platform lead | 2026-03 | 20 | 2 | 18 | 1 |", cap)
        self.assertNotIn("Bob Example", cap)
        self.assertIn("| None |", section_body(out, "Tests"))

    def test_multi_month_window_capacity_budget_and_list_valued_test_task(self):
        budget_file = self.reg / "budget.yaml"
        budget_file.write_text(
            budget_file.read_text(encoding="utf-8").rstrip("\n") + "\n"
            + "  - {id: B-004, item: Staging CDN, category: opex, approved: 80, committed: 60, period: 2026-04, origin: stated}\n"
            + "  - {id: B-005, item: May hosting, category: opex, approved: 150, period: 2026-05, origin: stated}\n"
            + "  - {id: B-006, item: Dropped tool, category: opex, approved: 50, period: 2026-03, status: cancelled, origin: stated}\n",
            encoding="utf-8",
        )
        tests_file = self.reg / "tests.yaml"
        tests_file.write_text(
            tests_file.read_text(encoding="utf-8").replace("task: T-002", "task: [T-002, T-004]"),
            encoding="utf-8",
        )

        code, out, err = tool("generate.py", self.root, "stage-plan", "--from", "2026-03-21", "--to", "2026-04-30", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Stage dates:** 2026-03-21 to 2026-04-30", out)
        self.assertIn("**End milestone:** not set", out)

        milestones = section_body(out, "Milestones")
        self.assertIn("`M-002`", milestones)
        self.assertNotIn("`M-001`", milestones)

        tasks = section_body(out, "Tasks")
        self.assertIn("`T-002`", tasks)
        self.assertIn("| `T-004` | Pick a payment vendor | none | Bob Example | not set | 2026-04-01 | medium | blocked |", tasks)

        cap = section_body(out, "Team and capacity")
        self.assertIn("| Bob Example | Web lead | 2026-03 | 20 | 0 | 20 | 1 |", cap)
        self.assertIn("| Bob Example | Web lead | 2026-04 | not provided | not provided | not provided | 1 |", cap)

        budget = section_body(out, "Budget")
        self.assertIn("`B-001`", budget)
        self.assertIn("| `B-004` | Staging CDN | opex | 2026-04 | 80 | not provided | 60 | 60 |", budget)
        self.assertNotIn("B-005", budget)
        self.assertNotIn("B-006", budget)

        tests = section_body(out, "Tests")
        self.assertIn("| `TST-002` | Login with valid credentials | `T-002`, `T-004` | acceptance | failed | Bob Example |", tests)

    def test_list_goal_tasks_tests_link_and_milestone_outside_window(self):
        tasks = self.reg / "tasks.yaml"
        text = tasks.read_text(encoding="utf-8").replace("id: T-001,", "id: T-001, tests: [TST-001],")
        tasks.write_text(re.sub(r"(id: T-001,.*?)goal: GL-001", r"\1goal: [GL-001]", text), encoding="utf-8")
        code, out, err = tool("generate.py", self.root, "stage-plan", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotIn("['GL-001']", out)
        self.assertIn("`TST-001`", section_body(out, "Tests"))
        code, _, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout")
        self.assertEqual(code, 2, err)
        self.assertIn("outside the stage", err)

    def test_quoted_setting_with_unknown_section_is_an_error(self):
        cfg = pc.load_config(self.root)
        cfg["doc_types"]["stage-plan"]["quoted_settings"] = ["vocabb.risk_level"]
        self.assertTrue(any("unknown config section" in e for e in pc.config_type_errors(cfg)))

    def test_open_tasks_due_before_the_stage_emit_a_note(self):
        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--from", "2026-03-21", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertRegex(err, r"note: \d+ open tasks are due before the stage starts and are not in its tables: .*T-001")
        self.assertNotIn("T-003", err)  # done
        self.assertNotIn("`T-001`", section_body(out, "Tasks"))

    def test_a_window_over_the_limit_is_refused(self):
        code, _, err = tool("generate.py", self.root, "stage-plan", "--from", "2026-01-01", "--to", "2036-01-01", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("121 months", err)
        self.assertEqual(tool("generate.py", self.root, "stage-plan", "--from", "2026-01-01", "--to", "2035-12-31", "--stdout")[0], 0)

    def test_undated_open_tasks_emit_note_only_for_open(self):
        tasks_file = self.reg / "tasks.yaml"
        tasks_file.write_text(
            tasks_file.read_text(encoding="utf-8").rstrip("\n") + "\n"
            + "  - {id: T-098, title: Finished undated, status: done, origin: stated}\n"
            + "  - {id: T-099, title: Open undated, status: not-started, origin: stated}\n",
            encoding="utf-8",
        )
        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: 1 open tasks have no due date: T-099", err)
        self.assertNotIn("T-098", err)
        tasks = section_body(out, "Tasks")
        self.assertNotIn("T-099", tasks)
        self.assertNotIn("T-098", tasks)

    def test_usage_errors_exit_2(self):
        for bad_args in (
            ("decision-log", "--milestone", "M-002", "--stdout"),
            ("decision-log", "--from", "2026-03-01", "--stdout"),
            ("work-order", "--to", "2026-03-31", "--stdout"),
            ("roadmap", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout"),
            ("stage-plan", "--task", "T-001", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout"),
            ("decision-log", "--task", "T-001", "--stdout"),
            ("stage-plan", "--stdout"),
            ("stage-plan", "--from", "2026-03-01", "--stdout"),
            ("stage-plan", "--to", "2026-03-31", "--stdout"),
            ("stage-plan", "--from", "2026-04-01", "--to", "2026-03-01", "--stdout"),
            ("stage-plan", "--milestone", "M-999", "--stdout"),
            ("stage-plan", "--milestone", "M-001", "--from", "2026-03-25", "--stdout"),
            ("stage-plan", "--from", "2026-02-30", "--to", "2026-03-10", "--stdout"),
        ):
            with self.subTest(args=bad_args):
                code, _, _ = tool("generate.py", self.root, *bad_args)
                self.assertEqual(code, 2)

        ms_file = self.reg / "milestones.yaml"
        ms_file.write_text(
            ms_file.read_text(encoding="utf-8").rstrip("\n") + "\n"
            + "  - {id: M-003, title: Open ended, start: 2026-05-01, status: not-started}\n",
            encoding="utf-8",
        )
        code, _, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-003", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("no due date", err)

    def test_structure_check_source_hashes_and_file_write(self):
        cfg = pc.load_config(self.root)
        code, out, err = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)

        w_code, w_out, w_err = tool("where.py", self.root, "stage-plan", "--hashes")
        self.assertEqual(w_code, 0, w_err)
        where_sh = [ln for ln in w_out.splitlines() if ln.startswith("source_hashes:")][0]
        fm_sh = [ln for ln in out.split("---")[1].splitlines() if ln.startswith("source_hashes:")]
        self.assertEqual(fm_sh, [where_sh])

        errs, _ = structure_check.check(self.root, cfg, out)
        self.assertEqual(errs, ["unreplaced {{placeholder}} left in text"])
        found = set(re.findall(r"\{\{(.*?)\}\}", structure_check.strip_fences(out)))
        self.assertEqual(found, {"title", "stage goal", "tolerance", "quality checks", "risk"})

        finished = re.sub(r"<!--.*?-->\n*", "", out, flags=re.S)
        finished = (
            finished.replace("{{title}}", "Beta launch")
            .replace("{{stage goal}}", "Deliver portal beta for ten users.")
            .replace("{{tolerance}}", "Time: not set; Cost: not set")
            .replace("{{quality checks}}", "Run TST-002 and verify GL-001 acceptance.")
            .replace("{{risk}}", "`R-001` Vendor delay: follow up with both vendors.")
            .replace("status: draft", "status: finished", 1)
        )
        errs, warns = structure_check.check(self.root, cfg, finished)
        self.assertEqual((errs, warns), ([], []))

        code, out_write, err_write = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--as-of", "2026-03-15", "--title", "Stage plan - Beta")
        self.assertEqual(code, 0, err_write)
        self.assertIn("wrote pmo/documents/Stage plan - Beta.md", out_write)
        target = self.root / "pmo/documents/Stage plan - Beta.md"
        self.assertTrue(target.is_file())
        before = target.read_bytes()

        code2, _, err2 = tool("generate.py", self.root, "stage-plan", "--milestone", "M-002", "--as-of", "2026-03-15", "--title", "Stage plan - Beta")
        self.assertEqual(code2, 3)
        self.assertIn("already exists", err2)
        self.assertEqual(target.read_bytes(), before)

    def test_empty_window_produces_valid_none_tables(self):
        cfg = pc.load_config(self.root)
        code, out, err = tool("generate.py", self.root, "stage-plan", "--from", "2026-08-01", "--to", "2026-08-31", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        for sec in ("Deliverables", "Milestones", "Tasks", "Team and capacity", "Budget", "Tests"):
            self.assertIn("| None |", section_body(out, sec), sec)
        errs, _ = structure_check.check(self.root, cfg, out)
        self.assertEqual(errs, ["unreplaced {{placeholder}} left in text"])


if __name__ == "__main__":
    unittest.main()
