"""Tests for scripts/renumber.py on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_renumber"""
import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "skills/pmo-docs/scripts/renumber.py"
RV = REPO / "skills/pmo-docs/scripts/render_views.py"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts"))
import pmo_common as pc  # noqa: E402


class TestRenumber(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.reg = self.root / "pmo/registers"
        self.docs = self.root / "pmo/documents"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self, *args):
        p = subprocess.run([sys.executable, str(TOOL), "--project", str(self.root), *args],
                           capture_output=True, text=True, encoding="utf-8")
        return p.returncode, p.stdout, p.stderr

    def append_entry(self, reg_name, entry_text):
        f = self.reg / f"{reg_name}.yaml"
        text = f.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        f.write_text(text + f"  - {entry_text}\n", encoding="utf-8")

    def task(self, id, title):
        return f"{{id: {id}, title: {title}, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}}"

    def test_lesson_duplicate_shows_its_summary(self):
        self.append_entry("lessons", "{id: LL-001, phase: close, category: process, summary: Duplicate summary text, root_cause: y, recommendation: z, owner: alice, status: open, origin: stated}")
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r'gets\s+LL-004\s.*"Duplicate summary text"')

    def test_01_no_arguments_on_clean_acme(self):
        tasks_before = (self.reg / "tasks.yaml").read_bytes()
        code, out, err = self.run_tool()
        self.assertEqual(code, 0, out + err)
        self.assertIn("no duplicate ids", out)
        self.assertEqual((self.reg / "tasks.yaml").read_bytes(), tasks_before)

    def test_02_add_second_t5_dry_run(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("duplicate T-005 in pmo/registers/tasks.yaml", out)
        self.assertIn("keeps T-005", out)
        self.assertIn("Write release notes", out)
        self.assertIn("owner alice", out)
        self.assertIn("gets  T-006", out)
        self.assertIn("Fix login timeout", out)
        self.assertIn("owner bob", out)
        self.assertIn("next, after the user agrees: renumber.py --apply", out)

    def test_03_apply_with_no_references(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")

        changes_before = (self.reg / "changes.yaml").read_bytes()

        code, out, err = self.run_tool("--apply")
        self.assertEqual(code, 0, out + err)

        tasks_lines = (self.reg / "tasks.yaml").read_text(encoding="utf-8").splitlines()
        self.assertIn("id: T-005", tasks_lines[-2])
        self.assertIn("id: T-006", tasks_lines[-1])
        self.assertIn("Fix login timeout", tasks_lines[-1])

        self.assertEqual((self.reg / "changes.yaml").read_bytes(), changes_before)

        rv_check = subprocess.run([sys.executable, str(RV), "--project", str(self.root), "--check"],
                                  capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(rv_check.returncode, 0, rv_check.stdout + rv_check.stderr)

    def test_04_references_dry_run_and_apply(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")
        self.append_entry("changes", "{id: CR-003, title: Dark mode follow up, requested_by: bob, date: 2026-03-08, description: desc, impact: imp, status: proposed, decided_by: null, decided_on: null, related_tasks: [T-005]}")
        self.append_entry("dependencies", "{id: D-003, type: internal, from: T-005, to: T-001, text: release notes need server, status: open}")

        draft_file = self.docs / "draft.md"
        draft_content = (
            "---\n"
            "title: Draft\n"
            "type: status-report\n"
            "project: acme\n"
            "manager: alice\n"
            "period: 2026-03\n"
            "status: draft\n"
            "last_updated: 2026-03-15\n"
            "---\n\n"
            "T-005 is blocked by vendor\n"
        )
        draft_file.write_text(draft_content, encoding="utf-8")

        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("references:", out)
        self.assertIn("pmo/registers/changes.yaml:4", out)
        self.assertIn("CR-003", out)
        self.assertIn("in related_tasks", out)
        self.assertIn("--rewrite pmo/registers/changes.yaml:4=T-006", out)
        self.assertIn("--keep pmo/registers/changes.yaml:4", out)

        self.assertIn("pmo/registers/dependencies.yaml:4", out)
        self.assertIn("D-003", out)
        self.assertIn("in from", out)
        self.assertIn("--rewrite pmo/registers/dependencies.yaml:4=T-006", out)
        self.assertIn("--keep pmo/registers/dependencies.yaml:4", out)

        self.assertIn("pmo/documents/draft.md:11", out)
        self.assertIn("draft", out)
        self.assertIn("T-005 is blocked by vendor", out)
        self.assertIn("next, after the user agrees: choose --rewrite or --keep for each reference, then renumber.py --apply <flags>", out)

        code_no_dec, out_no_dec, err_no_dec = self.run_tool("--apply")
        self.assertEqual(code_no_dec, 2)
        self.assertIn("has no decision", out_no_dec + err_no_dec)

        code_apply, out_apply, err_apply = self.run_tool(
            "--apply",
            "--rewrite", "pmo/registers/changes.yaml:4=T-006",
            "--keep", "pmo/registers/dependencies.yaml:4",
            "--keep", "pmo/documents/draft.md:11",
        )
        self.assertEqual(code_apply, 0, out_apply + err_apply)

        changes_text = (self.reg / "changes.yaml").read_text(encoding="utf-8")
        self.assertIn("related_tasks: [T-006]", changes_text)

        deps_text = (self.reg / "dependencies.yaml").read_text(encoding="utf-8")
        self.assertIn("from: T-005", deps_text)

        draft_text = draft_file.read_text(encoding="utf-8")
        self.assertIn("T-005 is blocked by vendor", draft_text)

    def test_05_finished_document_left_alone(self):
        fin_file = self.docs / "Decision log.md"
        fin_before = fin_file.read_bytes()

        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")

        fin_text = fin_file.read_text(encoding="utf-8").replace("status: draft", "status: finished") + "\nMentions T-005 in finished doc\n"
        fin_file.write_text(fin_text, encoding="utf-8")
        fin_after_edit = fin_file.read_bytes()

        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("left alone (finished):", out)
        self.assertIn("pmo/documents/Decision log.md:", out)

        code_app, out_app, err_app = self.run_tool("--apply")
        self.assertEqual(code_app, 0, out_app + err_app)
        self.assertEqual(fin_file.read_bytes(), fin_after_edit)

    def test_06_three_copies_of_t5(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Update payment gateway, team: web, group: ui, priority: high, owner: bob, status: not-started, due: 2026-03-26, period: 2026-03, notes: ''}")
        self.append_entry("changes", "{id: CR-003, title: Dark mode, requested_by: bob, date: 2026-03-08, description: desc, impact: imp, status: proposed, decided_by: null, decided_on: null, related_tasks: [T-005]}")

        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("keeps T-005", out)
        self.assertIn("gets  T-006", out)
        self.assertIn("gets  T-007", out)
        self.assertIn("--rewrite pmo/registers/changes.yaml:4=T-006", out)
        self.assertIn("--rewrite pmo/registers/changes.yaml:4=T-007", out)

        code_app, out_app, err_app = self.run_tool("--apply", "--rewrite", "pmo/registers/changes.yaml:4=T-007")
        self.assertEqual(code_app, 0, out_app + err_app)

        changes_text = (self.reg / "changes.yaml").read_text(encoding="utf-8")
        self.assertIn("related_tasks: [T-007]", changes_text)

        tasks_text = (self.reg / "tasks.yaml").read_text(encoding="utf-8")
        self.assertIn("id: T-005", tasks_text)
        self.assertIn("id: T-006", tasks_text)
        self.assertIn("id: T-007", tasks_text)

    def test_07_line_makes_second_copy_keeper(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")

        code, out, err = self.run_tool("--line", "pmo/registers/tasks.yaml:7", "--apply")
        self.assertEqual(code, 0, out + err)

        tasks_lines = (self.reg / "tasks.yaml").read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("id: T-005" in line and "Fix login timeout" in line for line in tasks_lines))
        self.assertTrue(any("id: T-006" in line and "Write release notes" in line for line in tasks_lines))
        self.assertIn("id: T-006", tasks_lines[-1])

    def test_08_prefixes_do_not_bleed(self):
        self.append_entry("decisions", "{id: DEC-002, title: Duplicate decision, status: proposed, decided_by: sam, date: 2026-03-09}")

        deps_before = (self.reg / "dependencies.yaml").read_bytes()

        code, out, err = self.run_tool("DEC-002")
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("dependencies.yaml", out)

        code_app, out_app, err_app = self.run_tool(
            "DEC-002", "--apply",
            "--keep", "pmo/registers/meetings.yaml:2",
            "--keep", "pmo/documents/2026-03 - Status report.md:47",
            "--keep", "pmo/documents/2026-03 - Status report.md:54",
        )
        self.assertEqual(code_app, 0, out_app + err_app)
        self.assertEqual((self.reg / "dependencies.yaml").read_bytes(), deps_before)

    def test_08b_prefixes_a_and_t_do_not_bleed(self):
        self.append_entry("assumptions", "{id: A-001, text: Duplicate assumption, owner: bob, status: open}")
        self.append_entry("tasks", "{id: T-001, title: Duplicate task, team: web, group: ui, priority: low, owner: bob, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        before = {n: (self.reg / f"{n}.yaml").read_bytes() for n in ("actions", "tests", "teams")}

        code, out, err = self.run_tool("A-001")
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("actions.yaml", out)

        code, out, err = self.run_tool("T-001")
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("tests.yaml", out)
        self.assertNotIn("teams.yaml", out)

        code, out, err = self.run_tool("A-001", "--apply")
        self.assertEqual(code, 1, out + err)  # T-001 remains
        for n, b in before.items():
            self.assertEqual((self.reg / f"{n}.yaml").read_bytes(), b, n)

    def test_09_duplicates_in_two_registers_fixed_in_one_apply(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")
        self.append_entry("milestones", "{id: M-003, title: Beta release, status: not-started, due: 2026-04-15, period: 2026-04}")
        self.append_entry("milestones", "{id: M-003, title: Duplicate beta, status: not-started, due: 2026-04-20, period: 2026-04}")

        code, out, err = self.run_tool("--apply")
        self.assertEqual(code, 0, out + err)

        rv_check = subprocess.run([sys.executable, str(RV), "--project", str(self.root), "--check"],
                                  capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(rv_check.returncode, 0, rv_check.stdout + rv_check.stderr)

    def test_10_id_narrowing_leaves_other_duplicate(self):
        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")
        self.append_entry("milestones", "{id: M-003, title: Beta release, status: not-started, due: 2026-04-15, period: 2026-04}")
        self.append_entry("milestones", "{id: M-003, title: Duplicate beta, status: not-started, due: 2026-04-20, period: 2026-04}")

        code, out, err = self.run_tool("T-005", "--apply")
        self.assertEqual(code, 1, out + err)
        self.assertIn("duplicate id M-003", out + err)

    def test_11_usage_errors(self):
        code, out, err = self.run_tool("T-001")
        self.assertEqual(code, 2)
        self.assertIn("ERROR id T-001 is not duplicated", err + out)

        code, out, err = self.run_tool("--line", "pmo/registers/tasks.yaml:2")
        self.assertEqual(code, 2)
        self.assertIn("holds no duplicate", err + out)

        self.append_entry("tasks", "{id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}")

        code, out, err = self.run_tool("--apply", "--rewrite", "pmo/registers/tasks.yaml:2=T-006")
        self.assertEqual(code, 2)
        self.assertIn("unknown reference line", err + out)

    def test_12_conflict_markers(self):
        tasks_file = self.reg / "tasks.yaml"
        tasks_before = tasks_file.read_bytes()
        conflict_text = (
            "tasks:\n"
            "<<<<<<< HEAD\n"
            "  - {id: T-005, title: Write release notes, team: platform, group: docs, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}\n"
            "=======\n"
            "  - {id: T-005, title: Fix login timeout, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: ''}\n"
            ">>>>>>> branch\n"
        )
        tasks_file.write_text(conflict_text, encoding="utf-8")

        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("merge conflict markers; resolve them first (references/git.md, Several writers)", out + err)
        self.assertEqual(tasks_file.read_text(encoding="utf-8"), conflict_text)

    def test_13_two_duplicated_ids_get_distinct_new_ids(self):
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-902", "Task 2"))
        self.append_entry("tasks", self.task("T-901", "Task 1 dup"))
        self.append_entry("tasks", self.task("T-902", "Task 2 dup"))
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn("gets  T-903", out)
        self.assertIn("gets  T-904", out)
        code_app, out_app, err_app = self.run_tool("--apply")
        self.assertEqual(code_app, 0, out_app + err_app)
        rv_check = subprocess.run([sys.executable, str(RV), "--project", str(self.root), "--check"],
                                  capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(rv_check.returncode, 0, rv_check.stdout + rv_check.stderr)

    def test_14_padding_is_kept(self):
        self.append_entry("tasks", self.task("T-007", "First"))
        self.append_entry("tasks", self.task("T-007", "Second"))
        code, out, err = self.run_tool("T-007")
        self.assertEqual(code, 1, out + err)
        self.assertIn("gets  T-008", out)

        self.append_entry("tasks", self.task("T-007", "Third"))
        self.append_entry("tasks", self.task("T-007", "Fourth"))
        code2, out2, err2 = self.run_tool("T-007")
        self.assertEqual(code2, 1, out2 + err2)
        self.assertIn("gets  T-008", out2)

    def test_15_double_quoted_id_is_renamed_and_stays_quoted(self):
        self.append_entry("tasks", '{id: "T-901", title: Task A, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: \'\'}')
        self.append_entry("tasks", '{id: "T-901", title: Task B, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: \'\'}')
        code, out, err = self.run_tool("T-901", "--apply")
        self.assertEqual(code, 0, out + err)
        tasks_lines = (self.reg / "tasks.yaml").read_text(encoding="utf-8").splitlines()
        self.assertTrue(any('id: "T-901"' in ln for ln in tasks_lines))
        self.assertTrue(any('id: "T-902"' in ln for ln in tasks_lines))

        self.append_entry("tasks", "{id: 'T-903', title: Task C, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        self.append_entry("tasks", "{id: 'T-903', title: Task D, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: ''}")
        code2, out2, err2 = self.run_tool("T-903", "--apply")
        self.assertEqual(code2, 0, out2 + err2)
        tasks_lines2 = (self.reg / "tasks.yaml").read_text(encoding="utf-8").splitlines()
        self.assertTrue(any("id: 'T-903'" in ln for ln in tasks_lines2))
        self.assertTrue(any("id: 'T-904'" in ln for ln in tasks_lines2))

    def test_16_earlier_key_ending_in_id_is_not_touched(self):
        self.append_entry("tasks", '{notes: "valid: T-901 here", id: T-901, title: Task 1, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03}')
        self.append_entry("tasks", '{notes: "valid: T-901 here", id: T-901, title: Task 2, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03}')
        code, out, err = self.run_tool("T-901", "--apply")
        self.assertEqual(code, 0, out + err)
        tasks_lines = (self.reg / "tasks.yaml").read_text(encoding="utf-8").splitlines()
        moved_line = tasks_lines[-1]
        self.assertIn("id: T-902", moved_line)
        self.assertIn('notes: "valid: T-901 here"', moved_line)

    def test_17_unrenameable_line_leaves_every_file_untouched(self):
        self.append_entry("tasks", '{"id": T-901, title: Task 1, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: \'\'}')
        self.append_entry("tasks", '{"id": T-901, title: Task 2, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, notes: \'\'}')
        before_reg = {f: f.read_bytes() for f in self.reg.glob("*.yaml")}
        before_docs = {f: f.read_bytes() for f in self.docs.glob("*.md")}
        code, out, err = self.run_tool("T-901", "--apply")
        self.assertEqual(code, 2)
        self.assertIn("cannot rename the id on", err)
        for f, b in before_reg.items():
            self.assertEqual(f.read_bytes(), b)
        for f, b in before_docs.items():
            self.assertEqual(f.read_bytes(), b)

    def test_18_two_ids_on_one_line_need_two_decisions(self):
        self.append_entry("risks", "{id: R-009, title: Risk 1, description: d1, probability: high, impact: high, owner: bob, mitigation: m1, status: open, origin: stated, raised: 2026-02-10, closed: null}")
        self.append_entry("risks", "{id: R-009, title: Risk 2, description: d2, probability: high, impact: high, owner: bob, mitigation: m2, status: open, origin: stated, raised: 2026-02-10, closed: null}")
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        self.append_entry("issues", "{id: I-009, title: Blocked by T-901 and R-009, description: desc, severity: low, owner: bob, status: open, origin: stated, raised: 2026-03-02, resolved: null, related_tasks: []}")

        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        m = re.search(r"--keep (pmo/registers/issues\.yaml:\d+)=T-901", out)
        self.assertIsNotNone(m, out)
        ref = m.group(1)
        self.assertIn(f"--keep {ref}=R-009", out)

        code_bare, out_bare, err_bare = self.run_tool("--apply", "--keep", ref)
        self.assertEqual(code_bare, 2)
        self.assertIn("mentions several duplicated ids", err_bare + out_bare)

        code_one, out_one, err_one = self.run_tool("--apply", "--rewrite", f"{ref}=T-902")
        self.assertEqual(code_one, 2)
        self.assertIn("has no decision", err_one + out_one)

        code_both, out_both, err_both = self.run_tool("--apply", "--rewrite", f"{ref}=T-902", "--rewrite", f"{ref}=R-010")
        self.assertEqual(code_both, 0, out_both + err_both)

        issues_text = (self.reg / "issues.yaml").read_text(encoding="utf-8")
        self.assertIn("Blocked by T-902 and R-010", issues_text)
        self.assertNotIn("Blocked by T-901", issues_text)
        self.assertNotIn("and R-009", issues_text)

    def test_19_changed_lines_print_when_another_duplicate_remains(self):
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        self.append_entry("risks", "{id: R-009, title: Risk 1, description: d1, probability: high, impact: high, owner: bob, mitigation: m1, status: open, origin: stated, raised: 2026-02-10, closed: null}")
        self.append_entry("risks", "{id: R-009, title: Risk 2, description: d2, probability: high, impact: high, owner: bob, mitigation: m2, status: open, origin: stated, raised: 2026-02-10, closed: null}")
        code, out, err = self.run_tool("T-901", "--apply")
        self.assertEqual(code, 1, out + err)
        self.assertIn("changed: pmo/registers/tasks.yaml:", out)
        self.assertIn("next: renumber.py", out)

    def test_20_rewrite_keeps_other_bytes(self):
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        notes_file = self.docs / "notes.md"
        raw_bytes = (
            b"---\r\n"
            b"title: Notes\r\n"
            b"type: status-report\r\n"
            b"project: acme\r\n"
            b"manager: alice\r\n"
            b"period: 2026-03\r\n"
            b"status: draft\r\n"
            b"last_updated: 2026-03-15\r\n"
            b"---\r\n"
            b"\x0cSee T-901."
        )
        notes_file.write_bytes(raw_bytes)
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        m = re.search(r"--rewrite (pmo/documents/notes\.md:\d+)=T-902", out)
        self.assertIsNotNone(m, out)
        ref = m.group(1)
        code_app, out_app, err_app = self.run_tool("--apply", "--rewrite", f"{ref}=T-902")
        self.assertEqual(code_app, 0, out_app + err_app)
        new_bytes = notes_file.read_bytes()
        self.assertEqual(new_bytes.replace(b"T-902", b"T-901"), raw_bytes)
        self.assertFalse(new_bytes.endswith(b"\n"))
        self.assertIn(b"\r\n", new_bytes)
        self.assertIn(b"\x0cSee T-902.", new_bytes)

    def test_21_non_utf8_document_is_skipped(self):
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        notes_file = self.docs / "notes.md"
        notes_file.write_bytes(b"caf\xe9")
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertEqual(out.count("skipped (not UTF-8 text): pmo/documents/notes.md"), 1)
        self.assertNotIn("Traceback", err + out)

    def test_22_document_symlink_out_is_not_written(self):
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        outside_file = self.tmp / "outside.md"
        outside_content = "---\ntitle: Outside\nstatus: draft\n---\nMentions T-901\n"
        outside_file.write_text(outside_content, encoding="utf-8")
        linked = self.docs / "linked.md"
        linked.symlink_to(outside_file)
        code, out, err = self.run_tool()
        self.assertIn("skipped (outside the project): pmo/documents/linked.md", out)
        code_app, out_app, err_app = self.run_tool("--apply")
        self.assertEqual(code_app, 0, out_app + err_app)
        self.assertEqual(outside_file.read_text(encoding="utf-8"), outside_content)

    def test_23_apply_flag_errors(self):
        self.append_entry("tasks", self.task("T-901", "Alpha one"))
        self.append_entry("tasks", self.task("T-901", "Alpha two"))
        self.append_entry("tasks", self.task("T-902", "Beta one"))
        self.append_entry("tasks", self.task("T-902", "Beta two"))
        self.append_entry(
            "changes",
            "{id: CR-003, title: One ref, requested_by: bob, date: 2026-03-08, description: d, impact: i, status: proposed, decided_by: null, decided_on: null, related_tasks: [T-901]}",
        )
        self.append_entry(
            "changes",
            "{id: CR-004, title: Multi ref, requested_by: bob, date: 2026-03-08, description: d, impact: i, status: proposed, decided_by: null, decided_on: null, related_tasks: [T-901, T-902]}",
        )
        ref1 = "pmo/registers/changes.yaml:4"
        ref2 = "pmo/registers/changes.yaml:5"
        bad_ref = "pmo/registers/changes.yaml:99"
        snapshot = {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}
        cases = [
            (["--rewrite", ref1], f"ERROR invalid --rewrite format: {ref1}"),
            (["--rewrite", "changes.yaml=T-903"], "ERROR invalid --rewrite format: changes.yaml=T-903"),
            (["--rewrite", "pmo/registers/changes.yaml:abc=T-903"], "ERROR invalid --rewrite format: pmo/registers/changes.yaml:abc=T-903"),
            (["--rewrite", f"{ref1}="], f"ERROR invalid --rewrite format: {ref1}="),
            (["--rewrite", f"{bad_ref}=T-903"], f"ERROR unknown reference line: {bad_ref}"),
            (["--rewrite", f"{ref1}=T-999"], f"ERROR T-999 is not a valid new id for {ref1}"),
            (["--rewrite", f"{ref1}=T-903", "--rewrite", f"{ref1}=T-903"], f"ERROR multiple decisions for {ref1}"),
            (["--keep", "changes.yaml=T-901"], "ERROR invalid --keep format: changes.yaml=T-901"),
            (["--keep", "pmo/registers/changes.yaml:abc=T-901"], "ERROR invalid --keep format: pmo/registers/changes.yaml:abc=T-901"),
            (["--keep", f"{ref1}="], f"ERROR invalid --keep format: {ref1}="),
            (["--keep", f"{bad_ref}=T-901"], f"ERROR unknown reference line: {bad_ref}"),
            (["--keep", f"{ref1}=T-999"], f"ERROR T-999 is not a valid id for {ref1}"),
            (["--keep", "changes.yaml"], "ERROR invalid --keep format: changes.yaml"),
            (["--keep", "pmo/registers/changes.yaml:abc"], "ERROR invalid --keep format: pmo/registers/changes.yaml:abc"),
            (["--keep", bad_ref], f"ERROR unknown reference line: {bad_ref}"),
            (["--keep", ref2], f"ERROR reference {ref2} mentions several duplicated ids; use --keep {ref2}=OLD-ID"),
            (["--keep", ref1, "--keep", f"{ref1}=T-901"], f"ERROR multiple decisions for {ref1}"),
            (["--rewrite", f"{ref1}=T-903", "--keep", ref1], f"ERROR multiple decisions for {ref1}"),
        ]
        for flags, expected in cases:
            with self.subTest(flags=flags):
                code, _, err = self.run_tool("--apply", *flags)
                self.assertEqual(code, 2, err)
                self.assertIn(expected, err)
                after = {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}
                self.assertEqual(after, snapshot)

    def test_24_only_duplicates_in_the_file(self):
        for name in ("changes", "issues", "requirements", "tests", "dependencies", "questions"):
            (self.reg / f"{name}.yaml").write_text(f"{name}: []\n", encoding="utf-8")
        (self.reg / "tasks.yaml").write_text(
            "tasks:\n  - " + self.task("T-005", "First") + "\n  - " + self.task("T-005", "Second") + "\n",
            encoding="utf-8",
        )
        code, out, err = self.run_tool("--line", "pmo/registers/tasks.yaml:3", "--apply")
        self.assertEqual(code, 0, out + err)
        loaded = pc.yaml.safe_load((self.reg / "tasks.yaml").read_text(encoding="utf-8"))["tasks"]
        self.assertEqual([(e["id"], e["title"]) for e in loaded], [("T-005", "Second"), ("T-006", "First")])
        rv_check = subprocess.run([sys.executable, str(RV), "--project", str(self.root), "--check"],
                                  capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(rv_check.returncode, 0, rv_check.stdout + rv_check.stderr)

    def test_25_id_inside_map_value(self):
        self.append_entry(
            "tasks",
            "{id: T-900, title: Linked task, team: web, group: ui, priority: low, owner: alice, status: not-started, due: 2026-03-28, period: 2026-03, x_links: {blocks: T-901}, notes: ''}",
        )
        pos = f"pmo/registers/tasks.yaml:{len((self.reg / 'tasks.yaml').read_text(encoding='utf-8').splitlines())}"
        self.append_entry("tasks", self.task("T-901", "First copy"))
        self.append_entry("tasks", self.task("T-901", "Second copy"))
        code, out, err = self.run_tool()
        self.assertEqual(code, 1, out + err)
        self.assertIn(pos, out)
        self.assertIn("in x_links", out)
        self.assertIn(f"--rewrite {pos}=T-902", out)
        code_app, out_app, err_app = self.run_tool("--apply", "--rewrite", f"{pos}=T-902")
        self.assertEqual(code_app, 0, out_app + err_app)
        loaded = pc.yaml.safe_load((self.reg / "tasks.yaml").read_text(encoding="utf-8"))["tasks"]
        linked = next(e for e in loaded if e["id"] == "T-900")
        self.assertEqual(linked["x_links"], {"blocks": "T-902"})
        rv_check = subprocess.run([sys.executable, str(RV), "--project", str(self.root), "--check"],
                                  capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(rv_check.returncode, 0, rv_check.stdout + rv_check.stderr)

    def test_26_write_failure_names_files_already_changed(self):
        from unittest import mock
        import renumber
        self.append_entry("tasks", self.task("T-901", "Task 1"))
        self.append_entry("tasks", self.task("T-901", "Task 2"))
        (self.docs / "notes.md").write_text(
            "---\ntitle: Notes\ntype: status-report\nproject: acme\nmanager: alice\n"
            "period: 2026-03\nstatus: draft\nlast_updated: 2026-03-15\n---\nSee T-901.\n", encoding="utf-8")
        code, out, err = self.run_tool()
        ref = re.search(r"--rewrite (pmo/documents/notes\.md:\d+)=T-902", out).group(1)
        real = pc.safe_write
        calls = []

        def flaky(project, rel, text):
            calls.append(rel)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(project, rel, text)

        stderr = io.StringIO()
        with mock.patch.object(pc, "safe_write", flaky), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(stderr):
            rc = renumber.main(["--project", str(self.root), "--apply", "--rewrite", f"{ref}=T-902"])
        self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 2)
        self.assertIn(f"ERROR cannot write {calls[1]}: disk full", stderr.getvalue())
        self.assertIn(f"already changed: {calls[0]}", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
