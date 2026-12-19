"""Tests for register fields, dependencies, tags, intake sources and ASCII ids/dates. Run from the repo root: python3 -m unittest tests.test_register_fields"""
import datetime
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
RENDER_VIEWS = REPO / "skills/pmo-docs/scripts/render_views.py"
ACME = REPO / "tests/fixtures/acme"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts"))
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts/_vendor"))
import generate  # noqa: E402
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402
import render_views as rv  # noqa: E402

REGS = ("tasks", "requirements", "issues")
ARABIC_DATE = "٢٠٢٦-٠٣-٠١"  # 2026-03-01 in Arabic-Indic digits
ARABIC_ID = "T-١٢"                                          # T-012


def run_render(project, *args):
    p = subprocess.run(
        [sys.executable, str(RENDER_VIEWS), "--project", str(project), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return p.returncode, p.stdout + p.stderr


def run(script, project, *args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), "--project", str(project), *args], capture_output=True, text=True)


class SubprojectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)
        self.data, _ = rv.read_registers(self.root, self.cfg)

    def errors(self, reg="tasks"):
        return rv.validate(self.data, self.cfg, root=self.root)

    def test_default_fields(self):
        for reg in REGS:
            self.assertIn("subproject", self.cfg["registers"][reg]["fields"], reg)
            self.assertEqual("subprojects", self.cfg["registers"][reg]["enums"]["subproject"], reg)

    def test_acme_validates_and_views_match(self):
        self.assertEqual([], self.errors())
        for name, text in rv.render(self.data, self.cfg).items():
            self.assertEqual(text, (self.root / "pmo" / "views" / name).read_text(encoding="utf-8"), name)

    def test_rejects_value_when_subprojects_empty(self):
        self.data["tasks"][0]["subproject"] = "api"
        errs = self.errors()
        self.assertTrue(any("`subprojects` in the config is empty" in e for e in errs), errs)

    def test_validates_listed_ids(self):
        self.cfg["subprojects"] = {"api": {}, "web": {}}
        self.data["tasks"][0]["subproject"] = "api"
        self.assertEqual([], self.errors())
        self.data["tasks"][0]["subproject"] = "mobile"
        self.assertTrue(any("subproject 'mobile' not in" in e for e in self.errors()))

    def test_column_hidden_until_used_then_summary(self):
        self.cfg["subprojects"] = {"api": {}, "web": {}}
        for reg in REGS:
            view = self.cfg["registers"][reg]["view"]
            self.assertNotIn("subproject", rv.render(self.data, self.cfg)[view], reg)
            self.data[reg][0]["subproject"] = "api"
            self.assertIn("subproject", rv.render(self.data, self.cfg)[view], reg)
        self.assertIn("## By sub-project", rv.render(self.data, self.cfg)[self.cfg["registers"]["tasks"]["view"]])


class IntakeSourceField(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.reg = self.root / "pmo/registers"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def _append_entry(self, path, entry_line):
        existing = path.read_text(encoding="utf-8")
        if existing and not existing.endswith("\n"):
            existing += "\n"
        path.write_text(existing + entry_line, encoding="utf-8")

    def test_source_fields_in_config_are_accepted(self):
        cfg = pc.load_yaml(pc.read(pc.SKILL / "assets" / "config.default.yaml"))
        cases = (
            (
                "tasks",
                "notes",
                '  - {id: T-005, title: Send vendor shortlist, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, notes: "from chat export, intake 2026-03-16", origin: stated}\n',
            ),
            (
                "actions",
                "source",
                '  - {id: ACT-003, text: Follow up with vendor, owner: bob, due: 2026-03-25, status: open, source: "from chat export, intake 2026-03-16", origin: stated}\n',
            ),
            (
                "decisions",
                "context",
                '  - {id: DEC-003, title: Confirm release window, context: "from chat export, intake 2026-03-16", decision: Keep Thursday releases, options: [Thursday, Friday], consequences: Predictable cadence, decided_by: sam, date: 2026-03-16, status: accepted, supersedes: null, related: [], origin: stated}\n',
            ),
            (
                "risks",
                "description",
                '  - {id: R-003, title: Late vendor reply, description: "from chat export, intake 2026-03-16", probability: medium, impact: high, owner: bob, mitigation: Follow up weekly, status: open, origin: stated, raised: 2026-03-16, closed: null}\n',
            ),
            (
                "issues",
                "description",
                '  - {id: I-005, title: Staging login timeout, description: "from chat export, intake 2026-03-16", severity: medium, owner: alice, status: open, origin: stated, raised: 2026-03-16, resolved: null, related_tasks: []}\n',
            ),
        )
        for register, field, entry_line in cases:
            with self.subTest(register=register, field=field):
                fields = cfg["registers"][register]["fields"]
                self.assertIn(field, fields)
                reg_file = self.reg / cfg["registers"][register]["file"]
                self._append_entry(reg_file, entry_line)
                code, out = run_render(self.root)
                self.assertEqual(code, 0, out)
                code, out = run_render(self.root, "--check")
                self.assertEqual(code, 0, out)

    def test_unknown_source_field_on_task_is_rejected(self):
        tasks_file = self.reg / "tasks.yaml"
        bad_line = '  - {id: T-005, title: Send vendor shortlist, team: web, group: ui, priority: medium, owner: bob, status: not-started, due: 2026-03-25, period: 2026-03, source: "from chat export, intake 2026-03-16", origin: stated}\n'
        self._append_entry(tasks_file, bad_line)
        code, out = run_render(self.root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("source", out)


class TaskDependsOn(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "acme"
        shutil.copytree(ACME, self.root)
        self.tasks = self.root / "pmo/registers/tasks.yaml"

    def test_acme_is_valid(self):
        r = run("render_views.py", self.root, "--check")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_cycle_is_reported(self):
        self.tasks.write_text(self.tasks.read_text().replace("depends_on: [T-001]", "depends_on: [T-004]").replace(
            "dependency: [D-002]", "depends_on: [T-002]"))
        r = run("render_views.py", self.root, "--check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("depends_on cycle T-002 -> T-004 -> T-002", r.stdout + r.stderr)

    def test_self_dependency_is_a_cycle(self):
        self.tasks.write_text(self.tasks.read_text().replace("depends_on: [T-001]", "depends_on: [T-002]"))
        self.assertIn("depends_on cycle T-002 -> T-002", run("render_views.py", self.root, "--check").stdout)

    def test_unknown_target_is_reported(self):
        self.tasks.write_text(self.tasks.read_text().replace("depends_on: [T-001]", "depends_on: [T-099]"))
        self.assertIn("T-099", run("render_views.py", self.root, "--check").stdout)

    def test_overdue_lists_waiting_tasks_and_drops_closed_targets(self):
        out = run("overdue.py", self.root, "--as-of", "2026-04-02").stdout
        self.assertIn("| T-002 | Design login page | bob | 2026-03-25 | medium | T-001 |", out)
        self.assertIn("| T-004 | Pick a payment vendor | bob | 2026-04-01 | medium | D-002 |", out)
        self.tasks.write_text(self.tasks.read_text().replace("status: in-progress, due: 2026-03-10", "status: done, due: 2026-03-10"))
        dep = self.root / "pmo/registers/dependencies.yaml"
        dep.write_text(dep.read_text().replace("to: vendor, text: Contract terms from vendor, status: open", "to: vendor, text: Contract terms from vendor, status: done"))
        blocked = run("overdue.py", self.root, "--as-of", "2026-04-02").stdout.split("## Blocked tasks")[1].split("## Tasks with no")[0]
        self.assertNotIn("T-002", blocked)
        self.assertIn("| T-004 |", blocked)  # still blocked by status
        self.assertNotIn("D-002", blocked)


class TagsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)

    def errors(self, tags, reg="tasks"):
        data, errs = rv.read_registers(self.root, self.cfg)
        data[reg][0]["tags"] = tags
        return errs + rv.validate(data, self.cfg, root=self.root)

    def test_every_id_register_has_tags(self):
        for name, reg in self.cfg["registers"].items():
            self.assertEqual("tags" in reg["fields"], name not in ("roster", "capacity"), name)

    def test_acme_validates_and_views_match(self):
        data, errs = rv.read_registers(self.root, self.cfg)
        self.assertEqual([], errs + rv.validate(data, self.cfg, root=self.root))
        for name, text in rv.render(data, self.cfg).items():
            self.assertEqual(text, (self.root / "pmo" / "views" / name).read_text(encoding="utf-8"), name)

    def test_valid_tags(self):
        for reg in ("tasks", "risks", "budget", "goals"):
            self.assertEqual([], self.errors(["api", "q3-2", "9x"], reg))

    def test_bad_tags_rejected(self):
        for bad, word in ((["API"], "tag 'API'"), (["a b"], "tag 'a b'"), (["-x"], "tag '-x'"), ([1], "tag 1"),
                          (["a", "a"], "duplicate"), ("api", "must be a list")):
            errs = self.errors(bad)
            self.assertTrue(any(word in e for e in errs), (bad, errs))

    def test_column_hidden_until_used(self):
        data, _ = rv.read_registers(self.root, self.cfg)
        for reg in ("tasks", "risks", "budget", "goals", "decisions"):
            view = self.cfg["registers"][reg]["view"]
            self.assertNotIn("| tags ", rv.render(data, self.cfg)[view], reg)
            data[reg][0]["tags"] = ["api"]
            self.assertIn("| tags ", rv.render(data, self.cfg)[view], reg)


class AsciiOnly(unittest.TestCase):
    def test_to_date(self):
        self.assertEqual(pc.to_date("2026-03-01"), datetime.date(2026, 3, 1))
        self.assertEqual(pc.to_date(datetime.date(2026, 3, 1)), datetime.date(2026, 3, 1))
        self.assertEqual(pc.to_date(datetime.datetime(2026, 3, 1, 9, 30)), datetime.date(2026, 3, 1))  # tolerant: front matter stamps
        with self.assertRaises(ValueError):
            pc.to_date(ARABIC_DATE)

    def test_real_date(self):
        self.assertTrue(render_views.real_date("2026-03-01"))
        self.assertTrue(render_views.real_date(datetime.date(2026, 3, 1)))
        self.assertFalse(render_views.real_date(ARABIC_DATE))
        self.assertFalse(render_views.real_date(datetime.datetime(2026, 3, 1, 9, 30)))

    def test_id_numbers_ignore_other_digits(self):
        self.assertEqual(pc.id_num("T-012"), 12)
        self.assertEqual(pc.id_num(ARABIC_ID), 0)
        self.assertEqual(generate.id_number("T-012"), 12)
        self.assertEqual(generate.id_number(ARABIC_ID), 0)


class FrontMatterInput(unittest.TestCase):
    RAW = "\ufeff---\r\ntitle: x\r\n---\r\nbody\r\n"

    def test_raw_string_is_not_normalised(self):
        self.assertEqual(pc.split_front_matter(self.RAW), (None, self.RAW))  # the caller reads with pc.read()

    def test_pc_read_normalises(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.md"
            f.write_bytes(self.RAW.encode("utf-8"))
            self.assertEqual(pc.split_front_matter(pc.read(f)), ({"title": "x"}, "body\n"))


class RequirementsAppliesToAndRelated(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)

    def _run(self, script, *args):
        p = subprocess.run([sys.executable, str(SCRIPTS / script), "--project", str(self.root), *args],
                           capture_output=True, text=True, encoding="utf-8")
        return p.returncode, p.stdout, p.stderr

    def test_applies_to_and_related_hidden_until_used_and_validated(self):
        # Unused: columns stay hidden in requirements.md
        code, out, err = self._run("render_views.py")
        self.assertEqual(code, 0, out + err)
        view = (self.root / "pmo/views/requirements.md").read_text(encoding="utf-8")
        self.assertNotIn("applies_to", view)
        self.assertNotIn("| related |", view)

        # Used: both columns appear and valid REQ id passes
        req_file = self.root / "pmo/registers/requirements.yaml"
        text = req_file.read_text(encoding="utf-8")
        req_file.write_text(
            text.replace("origin: stated}", 'applies_to: "Web app", related: [REQ-002], origin: stated}', 1),
            encoding="utf-8",
        )
        code, out, err = self._run("render_views.py")
        self.assertEqual(code, 0, out + err)
        view = (self.root / "pmo/views/requirements.md").read_text(encoding="utf-8")
        self.assertIn("| applies_to |", view)
        self.assertIn("Web app", view)
        self.assertIn("| related |", view)
        self.assertIn("REQ-002", view)

        # Unknown requirement id in related fails validation
        req_file.write_text(
            text.replace("origin: stated}", "related: [REQ-999], origin: stated}", 1),
            encoding="utf-8",
        )
        code, out, err = self._run("render_views.py")
        self.assertEqual(code, 1)
        self.assertIn("REQ-999", out + err)


if __name__ == "__main__":
    unittest.main()
