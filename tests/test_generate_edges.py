"""Edge-case tests for scripts/generate.py (usage errors, periods, week start, helpers, odd registers) on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_generate_edges"""
import contextlib
import datetime
import io
import re
import shutil
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(SCRIPTS))
import generate as gen  # noqa: E402
import pmo_common as pc  # noqa: E402
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # child scripts must leave no __pycache__ either


def run(project, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = gen.main(["--project", str(project), *args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Helpers(unittest.TestCase):
    def test_id_number(self):
        for v, want in (("T-012", 12), ("T-007", 7), ("T-", 0), ("T", 0), ("T-x", 0), (None, 0), (5, 0), ("A-B-003", 3), ("T-12b", 12), ("", 0)):
            self.assertEqual(gen.id_number(v), want, v)

    def test_majority_month_follows_the_fourth_day(self):
        d = datetime.date
        self.assertEqual(gen.majority_month((d(2026, 2, 23), d(2026, 3, 1))), "2026-02")
        self.assertEqual(gen.majority_month((d(2026, 2, 26), d(2026, 3, 4))), "2026-03")  # 3 days Feb, 4 days Mar
        self.assertEqual(gen.majority_month((d(2025, 12, 29), d(2026, 1, 4))), "2026-01")  # year boundary
        self.assertEqual(gen.majority_month((d(2024, 2, 26), d(2024, 3, 3))), "2024-02")  # leap year
        self.assertEqual(gen.majority_month((d(2026, 3, 1), d(2026, 3, 31))), "2026-03")  # a month window

    def test_format_id_list(self):
        self.assertEqual(gen.format_id_list(None), "none")
        self.assertEqual(gen.format_id_list([]), "none")
        self.assertEqual(gen.format_id_list([None, ""]), "none")
        self.assertEqual(gen.format_id_list("D-001"), "`D-001`")
        self.assertEqual(gen.format_id_list(["D-001", "D-002"]), "`D-001`, `D-002`")
        self.assertEqual(gen.format_id_list(("D-001", 2)), "`D-001`, `2`")

    def test_sort_key_priority_then_due_then_id(self):
        key = gen.task_sort_key_for({"vocab": {"priority_order": ["high", "low"]}})
        tasks = [
            {"id": "T-003", "priority": "low", "due": "2026-01-01"},
            {"id": "T-002", "priority": "high"},
            {"id": "T-001", "priority": "high", "due": "2026-05-01"},
            {"id": "T-004", "priority": "weird", "due": "2026-01-01"},
            {"id": "T-005"},
            {"id": "T-010", "priority": "high", "due": "2026-05-01"},
        ]
        self.assertEqual([t["id"] for t in sorted(tasks, key=key)], ["T-001", "T-010", "T-002", "T-003", "T-005", "T-004"])  # unknown priorities last, by name

    def test_sort_key_without_a_priority_vocab(self):
        key = gen.task_sort_key_for({})
        self.assertEqual([t["id"] for t in sorted([{"id": "T-002", "due": "2026-02-01"}, {"id": "T-001"}, {"id": "T-003", "due": "2026-01-01"}], key=key)],
                         ["T-003", "T-002", "T-001"])

    def test_partition_matches_team_id_or_heading_ignoring_case(self):
        teams = [{"id": "b", "heading": "Back End", "order": 2}, {"id": "a", "heading": "Front", "order": 1}, {"id": "c"}]
        tasks = [{"id": "T-001", "team": "A"}, {"id": "T-002", "team": " back end "}, {"id": "T-003", "team": "zzz"}, {"id": "T-004"}, {"id": "T-005", "team": ""}]
        ordered, by_team, none = gen.partition_tasks_by_team(tasks, teams)
        self.assertEqual([t["id"] for t in ordered], ["a", "b", "c"])
        self.assertEqual({k: [t["id"] for t in v] for k, v in by_team.items()}, {"a": ["T-001"], "b": ["T-002"], "c": []})
        self.assertEqual([t["id"] for t in none], ["T-003", "T-004", "T-005"])

    def test_partition_with_no_teams(self):
        self.assertEqual(gen.partition_tasks_by_team([{"id": "T-001", "team": "a"}], []), ([], {}, [{"id": "T-001", "team": "a"}]))

    def test_extract_comments(self):
        self.assertEqual(gen.extract_comments("a <!-- one --> b <!--\ntwo\n-->"), "<!-- one -->\n\n<!--\ntwo\n-->")
        self.assertEqual(gen.extract_comments("no comments"), "")


class Cli(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.docs = self.root / "pmo/documents"
        self.cfg = self.root / "pmo/config.yaml"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def add_config(self, text):
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8") + text, encoding="utf-8")

    def test_missing_project_folder_exits_2(self):
        code, _, err = run(self.root / "nope", "decision-log")
        self.assertEqual(code, 2)
        self.assertIn("project folder not found", err)

    def test_no_arguments_and_bad_flag_exit_2(self):
        self.assertEqual(run(self.root)[0], 2)
        self.assertEqual(run(self.root, "decision-log", "--nope")[0], 2)

    def test_bad_as_of_exits_2(self):
        for bad in ("2026-02-30", "2026-13-01", "x", "2026-3-1"):
            code, _, err = run(self.root, "status-report", "--stdout", "--as-of", bad)
            self.assertEqual(code, 2, bad)

    def test_bad_period_exits_2_and_writes_nothing(self):
        before = sorted(p.name for p in self.docs.iterdir())
        for bad in ("2026-13", "2026-00", "2026-W00", "2026-W54", "2025-W53", "26-03", "March", "2026-3", "2026-W1"):
            code, _, err = run(self.root, "status-report", bad)
            self.assertEqual(code, 2, bad)
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), before)

    def test_week_flag_and_explicit_period(self):
        code, out, err = run(self.root, "status-report", "--week", "--as-of", "2026-03-11", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("2026-W11", out)

    def test_week_flag_at_year_boundaries(self):
        # 2027-01-01 is a Friday in ISO week 2026-W53; 2025-12-29 is the Monday of 2026-W01
        for as_of, week in (("2027-01-01", "2026-W53"), ("2025-12-29", "2026-W01"), ("2024-12-30", "2025-W01")):
            code, out, err = run(self.root, "status-report", "--week", "--as-of", as_of, "--stdout")
            self.assertEqual(code, 0, err)
            self.assertIn(week, out, as_of)

    def test_month_period_in_a_leap_year(self):
        code, out, err = run(self.root, "status-report", "2024-02", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("2024-02", out)

    def test_as_of_before_and_after_the_period(self):
        for as_of in ("2020-01-01", "2030-12-31"):
            code, out, err = run(self.root, "status-report", "2026-03", "--as-of", as_of, "--stdout")
            self.assertEqual(code, 0, err)
            self.assertIn(as_of, out)

    def test_week_start_sunday_changes_the_window(self):
        a = run(self.root, "status-report", "2026-W11", "--stdout")[1]
        text = self.cfg.read_text(encoding="utf-8").replace("project:\n", "project:\n  week_start: sunday\n", 1)
        self.cfg.write_text(text, encoding="utf-8")
        code, b, err = run(self.root, "status-report", "2026-W11", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertNotEqual(a, b)

    def test_bad_week_start_exits_2(self):
        text = self.cfg.read_text(encoding="utf-8").replace("project:\n", "project:\n  week_start: someday\n", 1)
        self.cfg.write_text(text, encoding="utf-8")
        code, _, err = run(self.root, "status-report", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("ERROR", err)

    def test_existing_document_is_never_overwritten_but_stdout_still_works(self):
        target = self.docs / "Decision log.md"
        self.assertTrue(target.exists())
        before = target.read_bytes()
        code, _, err = run(self.root, "decision-log")
        self.assertEqual(code, 3)
        self.assertIn("already exists", err)
        self.assertEqual(target.read_bytes(), before)
        code, out, _ = run(self.root, "decision-log", "--stdout")
        self.assertEqual(code, 0)
        self.assertTrue(out)
        self.assertEqual(target.read_bytes(), before)

    def test_writes_a_new_document_and_creates_the_folder(self):
        shutil.rmtree(self.docs)
        code, out, err = run(self.root, "decision-log")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote ", out)
        self.assertEqual(len(list(self.docs.glob("*.md"))), 1)
        # a second run is refused (exit 3), the first file untouched
        self.assertEqual(run(self.root, "decision-log")[0], 3)

    def test_unknown_type_lists_known_types(self):
        code, _, err = run(self.root, "nope")
        self.assertEqual(code, 2)
        self.assertIn("known types", err)
        self.assertIn("decision-log", err)

    def test_a_type_with_generator_true_but_no_generator_function_exits_2(self):
        self.add_config("\ndoc_types:\n  business-case:\n    generator: true\n")
        code, _, err = run(self.root, "business-case")
        self.assertEqual(code, 2)
        self.assertIn("no generator configured", err)

    def test_missing_template_exits_2(self):
        self.add_config("\ndoc_types:\n  decision-log:\n    template: nope.md\n")
        code, _, err = run(self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_template_name_that_leaves_the_project_exits_2(self):
        self.add_config("\ndoc_types:\n  decision-log:\n    template: ../../../etc/hostname\n")
        code, _, err = run(self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("ERROR", err)

    def test_config_errors_exit_2_before_any_write(self):
        self.add_config("\nregisters:\n  tasks: {file: ../outside.yaml}\n")
        before = sorted(p.name for p in self.docs.iterdir())
        code, _, err = run(self.root, "status-report", "2026-06")
        self.assertEqual(code, 2)
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), before)

    def test_unicode_rtl_and_pipe_in_a_task_title_reach_the_report(self):
        reg = self.root / "pmo/registers/tasks.yaml"
        reg.write_text(reg.read_text(encoding="utf-8").replace("Set up staging server", "\u0645\u0647\u0645\u0629 \u2713 a|b"), encoding="utf-8")
        code, out, err = run(self.root, "status-report", "2026-03", "--as-of", "2026-03-20", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("\u0645\u0647\u0645\u0629 \u2713", out)

    def test_empty_task_register_breaks_the_references_to_it(self):
        (self.root / "pmo/registers/tasks.yaml").write_text("", encoding="utf-8")
        before = sorted(p.name for p in self.docs.iterdir())
        code, _, err = run(self.root, "status-report", "2026-06")
        self.assertEqual(code, 1)
        self.assertIn("is not an id in tasks", err)
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), before)

    def test_every_generator_runs_with_no_entries_in_any_register(self):
        for f in (self.root / "pmo/registers").glob("*.yaml"):
            f.write_text("", encoding="utf-8")
        for t in ("status-report", "project-plan", "team-checklist", "decision-log", "scope-wbs", "work-order", "delivery-report", "budget-report", "defect-gap-report", "lessons-learned", "benefits-review", "stakeholder-plan", "raci-matrix", "stage-plan", "gate-review", "exception-report", "acceptance-certificate", "capacity-plan", "go-live-plan", "sprint-review", "weekly-plan", "roadmap", "quality-plan", "meeting-agenda", "test-acceptance", "functional-requirements", "handover-plan", "project-closure", "client-summary", "stakeholder-update", "project-charter", "retrospective", "client-questions", "benefits-management-plan", "risk-management-plan", "schedule-management-plan", "cost-management-plan", "communications-management-plan", "change-management-plan"):
            extra = ("--from", "2026-03-01", "--to", "2026-03-31") if t in ("stage-plan", "gate-review") else ()
            code, out, err = run(self.root, t, *extra, "--stdout")
            self.assertEqual(code, 0, (t, err))
            self.assertTrue(out.startswith("---\n"), t)

    def test_invalid_register_yaml_exits_1(self):
        (self.root / "pmo/registers/tasks.yaml").write_text("- id: T-001\n  title: [unclosed\n", encoding="utf-8")
        code, _, err = run(self.root, "status-report", "2026-06", "--stdout")
        self.assertEqual(code, 1)
        self.assertIn("ERROR", err)

    def test_dropped_task_is_not_done(self):
        tasks_file = self.root / "pmo/registers/tasks.yaml"
        tasks_text = tasks_file.read_text(encoding="utf-8")
        tasks_file.write_text(tasks_text.replace("status: not-started", "status: dropped", 1), encoding="utf-8")

        code, out, err = run(self.root, "status-report", "2026-03", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("1/3 tasks done (33%)", out)
        self.assertIn("**Progress:** 1/3 tasks done (33%)", out)
        self.assertIn("| medium | 0 / 1 |", out)
        self.assertIn("| Web | 0 / 1 |", out)

        code_chk, out_chk, err_chk = run(self.root, "team-checklist", "2026-03", "--stdout")
        self.assertEqual(code_chk, 0, err_chk)
        t2_lines = [ln for ln in out_chk.splitlines() if "`T-002`" in ln]
        self.assertTrue(t2_lines)
        self.assertFalse(any(ln.strip().startswith("- [x]") for ln in t2_lines))
        self.assertTrue(any(ln.strip().startswith("- [ ]") for ln in t2_lines))

    def test_blocked_task_of_an_earlier_period_is_listed(self):
        code, out, err = run(self.root, "status-report", "--week", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        blockers_section = out.split("## Blockers and decisions needed")[1].split("## ")[0]
        self.assertIn("T-004", blockers_section)
        progress_line = [ln for ln in out.splitlines() if ln.startswith("**Progress:**")][0]
        self.assertIn("0/0 tasks done (0%)", progress_line)
        priority_section = out.split("## Progress by priority")[1].split("## Planned next")[0]
        self.assertNotIn("T-004", priority_section)

    def test_name_with_dotdot_exits_2(self):
        self.add_config("\ndoc_types:\n  decision-log:\n    name: '../../../escaped-{title}.md'\n")
        escaped_file = self.root.parent / "escaped-Decision log.md"
        code, _, err = run(self.root, "decision-log")
        self.assertEqual(code, 2)
        self.assertIn("ERROR config", err)
        self.assertFalse(escaped_file.exists())

    def test_dangling_symlink_document_is_refused(self):
        target = self.docs / "Decision log.md"
        if target.exists():
            target.unlink()
        outside_target = self.root.parent / "outside_decision_log.md"
        if outside_target.exists():
            outside_target.unlink()
        target.symlink_to(outside_target)
        code, out, err = run(self.root, "decision-log")
        self.assertEqual(code, 2)
        self.assertIn("must stay inside the project", err)
        self.assertFalse(outside_target.exists())

    def test_title_with_traversal_or_empty_exits_2_without_writing(self):
        before = sorted(p.name for p in self.docs.iterdir())
        for bad in ("a/b", "a\\b", "../escape", "sub/../x", "", "   "):
            with self.subTest(title=bad):
                code, _, err = run(self.root, "work-order", "--title", bad)
                self.assertEqual(code, 2, err)
                self.assertIn("title", err)
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), before)
        self.assertFalse((self.root / "escape.md").exists())

    def test_shell_characters_in_title_exit_2_and_unicode_letters_work(self):
        before = sorted(p.name for p in self.docs.iterdir())
        for bad in ("a;b", "$(id)", "a`b`", "a&b", "a|b", "a<b", "a>b", "a\nb", "a\x07b"):
            with self.subTest(title=bad):
                code, _, err = run(self.root, "work-order", "--title", bad)
                self.assertEqual(code, 2, err)
                self.assertIn("title cannot contain", err)
        self.assertEqual(sorted(p.name for p in self.docs.iterdir()), before)
        code, _, err = run(self.root, "work-order", "--title", "أمر عمل")
        self.assertEqual(code, 0, err)


class Odd(unittest.TestCase):
    """Registers with entries the Acme data does not have: missing fields, odd shapes, dates outside the period."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.reg = self.root / "pmo/registers"
        for name in ("requirements", "tests", "questions"):  # they point at tasks or requirements, and tasks point back at tests
            self.put(name, "")
        tasks = self.reg / "tasks.yaml"
        tasks.write_text(re.sub(r", tests: \[[^\]]*\]", "", tasks.read_text(encoding="utf-8")), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def put(self, name, text):
        (self.reg / f"{name}.yaml").write_text(text, encoding="utf-8")

    def gen(self, *args):
        code, out, err = run(self.root, *args, "--stdout")
        self.assertEqual(code, 0, err)
        return out, err

    def test_tasks_with_no_team_no_group_no_priority_or_unknown_priority(self):
        self.put("tasks", "tasks:\n"
                 "  - {id: T-001, title: Lone, status: not-started, period: 2026-03}\n"
                 "  - {id: T-002, title: Odd team, group: g1, status: not-started, period: 2026-03}\n"
                 "  - {id: T-003, title: Known, team: platform, priority: high, status: not-started, period: 2026-03}\n")
        plan, _ = self.gen("project-plan", "2026-03")
        self.assertIn("### No team - not set", plan)
        no_team = plan[plan.index("### No team"):]
        self.assertLess(no_team.index("**g1**"), no_team.index("**no group**"))  # "no group" sorts last
        self.assertIn("- Lone `T-001`", plan)
        report, _ = self.gen("status-report", "2026-03")
        self.assertIn("| not set | 0 / 2 | 0 | 0 |", report)  # T-001 and T-002 have no priority
        self.assertIn("| No team | 0 / 2 | 0 | 0 |", report)

    def test_team_without_tasks_is_left_out_of_the_checklist(self):
        self.put("tasks", "tasks:\n  - {id: T-001, title: A, team: platform, status: not-started, period: 2026-03}\n  - {id: T-002, title: B, team: platform, status: not-started, period: 2026-03}\n")
        for t in ("project-plan", "team-checklist"):
            out, _ = self.gen(t, "2026-03")
            self.assertIn("Platform", out)
            self.assertNotIn("### Web", out)

    def test_tasks_dated_only_by_due_are_counted_by_the_window(self):
        self.put("tasks", "tasks:\n"
                 "  - {id: T-001, title: In week, status: not-started, due: 2026-03-11}\n"
                 "  - {id: T-002, title: Next week, status: not-started, due: 2026-03-18}\n"
                 "  - {id: T-004, title: Undated, status: not-started}\n")
        out, err = self.gen("status-report", "2026-W11")
        self.assertIn("`T-001`", out)
        self.assertNotIn("`T-002`", out)
        self.assertIn("1 tasks have no period or due date: T-004", err)

    def test_more_than_ten_unplaced_tasks_are_summarised(self):
        rows = "".join(f"  - {{id: T-{i:03d}, title: x, status: not-started}}\n" for i in range(1, 13))
        self.put("tasks", "tasks:\n" + rows)
        _, err = self.gen("status-report", "2026-03")
        self.assertIn("12 tasks have no period or due date: T-001, T-002, T-003, T-004, T-005, T-006, T-007, T-008, T-009, T-010, and 2 more", err)

    def test_done_tasks_from_earlier_periods_are_counted_before(self):
        self.put("tasks", "tasks:\n"
                 "  - {id: T-001, title: a, status: done, period: 2026-01}\n"
                 "  - {id: T-002, title: b, status: done, due: 2026-02-10}\n"
                 "  - {id: T-003, title: c, status: done}\n"
                 "  - {id: T-004, title: d, status: done, period: 2026-03}\n"
                 "  - {id: T-005, title: e, status: done, period: 2026-04}\n")
        out, _ = self.gen("status-report", "2026-03")
        self.assertIn("completed before 2026-03: 2.", out)

    def test_milestones_by_period_by_due_and_closed_ones(self):
        self.put("milestones", "milestones:\n"
                 "  - {id: M-001, title: By period, period: 2026-03, status: done}\n"
                 "  - {id: M-002, title: By due, due: 2026-03-31, status: not-started}\n"
                 "  - {id: M-003, title: Outside, due: 2026-05-31, status: not-started}\n"
                 "  - {id: M-005, title: Undated, status: not-started}\n")
        out, _ = self.gen("team-checklist", "2026-03")
        self.assertIn("- [x] By period `M-001`", out)
        self.assertIn("- [ ] By due `M-002`", out)
        for gone in ("M-003", "M-005"):
            self.assertNotIn(gone, out)
        self.put("milestones", "milestones: []\n")
        self.assertIn("- None", self.gen("team-checklist", "2026-03")[0])

    def test_status_report_milestones_use_the_14_day_look_ahead(self):
        # window 2026-W11 is 9-15 March; the cutoff is 29 March
        self.put("milestones", "milestones:\n"
                 "  - {id: M-001, title: Soon, due: 2026-03-29, status: not-started}\n"
                 "  - {id: M-002, title: Later, due: 2026-03-30, status: not-started}\n"
                 "  - {id: M-003, title: Done in week, due: 2026-03-10, status: done}\n"
                 "  - {id: M-004, title: Done outside, due: 2026-03-20, status: done}\n"
                 "  - {id: M-005, title: Overdue, due: 2025-01-01, status: not-started}\n")
        out, _ = self.gen("status-report", "2026-W11")
        ms = out[out.index("## Milestones"):out.index("## Notes on data")]
        for want in ("M-001", "M-003", "M-005"):
            self.assertIn(want, ms)
        for gone in ("M-002", "M-004"):
            self.assertNotIn(gone, ms)

    def test_decision_shapes(self):
        self.put("decisions", "decisions:\n"
                 "  - {id: DEC-000, status: accepted, date: 2026-02-01}\n"
                 "  - {id: DEC-001, status: accepted, options: one, supersedes: DEC-000, related: [DEC-002, null], date: 2026-03-01}\n"
                 "  - {id: DEC-002, status: proposed, options: [], consequences: x, supersedes: [DEC-001], date: 2026-03-02}\n"
                 "  - {id: DEC-003, status: proposed}\n")
        out, _ = self.gen("decision-log")
        self.assertIn("`DEC-000`, `DEC-002`", out)
        self.assertIn("`DEC-001`", out)
        self.assertIn("not recorded", out)
        self.assertEqual(out.count("DEC-003"), out.count("DEC-003"))

    def test_goal_objectives_as_text_as_list_and_missing(self):
        self.put("goals", "goals:\n"
                 "  - {id: GL-001, status: done, title: Text goal, objectives: Ship it}\n"
                 "  - {id: GL-002, status: done, title: List goal, objectives: [A, null, B]}\n"
                 "  - {id: GL-003, status: done, title: No goal}\n"
                 "  - {id: GL-010, status: done, title: Last}\n")
        out, _ = self.gen("project-plan")
        self.assertIn("- Ship it", out)
        self.assertIn("- A\n- B", out)
        self.assertIn("- not recorded", out)
        self.assertLess(out.index("GL-003"), out.index("GL-010"))

    def test_roster_entries_without_role_or_name(self):
        with open(self.reg / "roster.yaml", "a", encoding="utf-8") as f:
            f.write("  - {slug: a-b}\n  - {slug: lead, role: Lead}\n")
        out, _ = self.gen("project-plan")
        self.assertIn("| not set | a-b |", out)
        self.assertIn("| Lead | lead |", out)

    def test_changes_and_decisions_outside_the_week_are_left_out(self):
        self.put("changes", "changes:\n  - {id: CR-001, title: In, status: proposed, date: 2026-03-09}\n  - {id: CR-002, title: Out, status: proposed, date: 2026-03-16}\n  - {id: CR-003, title: No date, status: proposed}\n")
        out, _ = self.gen("status-report", "2026-W11")
        section = out[out.index("## Decisions and changes"):out.index("## Risks")]
        self.assertIn("CR-001", section)
        self.assertNotIn("CR-002", section)
        self.assertNotIn("CR-003", section)

    def test_schedule_naming_project_playbook_passes_config_errors(self):
        playbooks = self.root / "pmo/playbooks"
        playbooks.mkdir(parents=True, exist_ok=True)
        (playbooks / "retro-prep.md").write_text("# Retro prep\n", encoding="utf-8")
        cfg_file = self.root / "pmo/config.yaml"
        cfg_text = cfg_file.read_text(encoding="utf-8")
        cfg_file.write_text(cfg_text + '\nschedule:\n  - {recipe: retro-prep, when: "Fri 16:00"}\n', encoding="utf-8")
        out, _ = self.gen("decision-log")
        self.assertIn("Decision log", out)

    def test_mixed_group_and_team_order_values_sort_cleanly(self):
        tasks = (self.reg / "tasks.yaml").read_text(encoding="utf-8")
        (self.reg / "tasks.yaml").write_text(tasks.replace("group: infra", "group: 2026"), encoding="utf-8")
        teams = (self.reg / "teams.yaml").read_text(encoding="utf-8")
        (self.reg / "teams.yaml").write_text(teams.replace("order: 2", 'order: "2"'), encoding="utf-8")
        out_chk, _ = self.gen("team-checklist", "2026-03")
        self.assertIn("**2026**", out_chk)
        out_rep, _ = self.gen("status-report", "2026-03")
        self.assertIn("Platform", out_rep)

    def test_line_breaks_in_register_text_inlined_outside_tables(self):
        tasks = (self.reg / "tasks.yaml").read_text(encoding="utf-8")
        injected = r'"Design login\n## Injected heading {{x}} <!-- c -->"'
        (self.reg / "tasks.yaml").write_text(tasks.replace("Design login page", injected), encoding="utf-8")
        for doc in ("status-report", "team-checklist", "project-plan"):
            out, _ = self.gen(doc, "2026-03")
            for line in out.splitlines():
                self.assertFalse(line.startswith("## Injected"), f"{doc} has line starting with '## Injected': {line}")
            self.assertIn("Design login ## Injected heading {{x}} &lt;!-- c -->", out)

    def test_draft_language_region_code(self):
        cfg_file = self.root / "pmo/config.yaml"
        orig_cfg = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg_file.read_text(encoding="utf-8"))
        cfg_file.write_text(orig_cfg + "\nlanguages:\n  draft: en-GB\n  en-GB: {label: EN, dir: ltr}\n", encoding="utf-8")
        out, _ = self.gen("decision-log")
        self.assertIn("Decision log", out)

        cfg_file.write_text(orig_cfg + "\nlanguages:\n  draft: ar\n  ar: {label: AR, dir: rtl}\n", encoding="utf-8")
        code, out_ar, err_ar = run(self.root, "decision-log", "--stdout")
        self.assertEqual(code, 0, err_ar)
        self.assertIn("## الملخص", out_ar)

        cfg_file.write_text(orig_cfg + "\nlanguages:\n  draft: xx\n  xx: {label: XX, dir: ltr}\n", encoding="utf-8")
        code, _, err = run(self.root, "decision-log", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("languages.xx.strings", err)

    def test_blockers_use_pending_status_not_first_vocab_value(self):
        cfg_file = self.root / "pmo/config.yaml"
        cfg_text = cfg_file.read_text(encoding="utf-8")
        reordered = cfg_text + "\nvocab:\n  decision_status: [accepted, proposed, superseded]\n"
        cfg_file.write_text(reordered, encoding="utf-8")
        out, _ = self.gen("status-report", "2026-03")
        blockers = out.split("## Blockers and decisions needed")[1].split("## ")[0]
        self.assertIn("DEC-002", blockers)
        self.assertNotIn("DEC-001", blockers)

    def test_milestone_period_takes_precedence_over_due(self):
        ms = (self.reg / "milestones.yaml").read_text(encoding="utf-8")
        ms_mod = ms.replace("due: 2026-04-30", "due: 2026-03-30").replace("period: 2026-03, ", "")
        (self.reg / "milestones.yaml").write_text(ms_mod, encoding="utf-8")
        out, _ = self.gen("team-checklist", "2026-03")
        target_check = out.split("## End-of-period target check")[1]
        self.assertNotIn("M-002", target_check)
        self.assertIn("M-001", target_check)

    def test_closed_period_report_drops_later_raised_issues_and_risks(self):
        out, _ = self.gen("status-report", "2026-02", "--as-of", "2026-03-15")
        self.assertNotIn("I-003", out)
        self.assertIn("**Overall:** amber - open risk R-001 has high impact", out)
        self.assertIn("overdue measured at 2026-02-28; registers read on 2026-03-15", out)

        issues = (self.reg / "issues.yaml").read_text(encoding="utf-8")
        (self.reg / "issues.yaml").write_text(issues.replace("raised: 2026-03-08", "raised: 2026-02-20"), encoding="utf-8")
        out2, _ = self.gen("status-report", "2026-02", "--as-of", "2026-03-15")
        self.assertIn("open issue I-003 has high severity", out2)

        (self.reg / "issues.yaml").write_text(issues.replace("raised: 2026-03-08", "raised: null"), encoding="utf-8")
        out3, _ = self.gen("status-report", "2026-02", "--as-of", "2026-03-15")
        self.assertIn("open issue I-003 has high severity", out3)


if __name__ == "__main__":
    unittest.main()
