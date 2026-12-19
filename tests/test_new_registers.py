"""Tests for the requirements, tests, environments, permissions, facts, lessons, benefits, stakeholders and raci registers on a temp copy of tests/fixtures/acme.
Run from repo root: python3 -m unittest tests.test_new_registers
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RENDER_VIEWS = REPO / "skills/pmo-docs/scripts/render_views.py"
SETUP = REPO / "skills/pmo-docs/scripts/setup.py"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts"))
import pmo_common as pc  # noqa: E402


def run_render(project, *args):
    p = subprocess.run([sys.executable, str(RENDER_VIEWS), "--project", str(project), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def run_setup(project, *args):
    p = subprocess.run([sys.executable, str(SETUP), "--project", str(project), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


class NewRegisters(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.reg = self.root / "pmo/registers"
        self.views = self.root / "pmo/views"
        self.cfg_file = self.root / "pmo/config.yaml"

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def append(self, name, line):
        with open(self.reg / f"{name}.yaml", "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def write_config(self, extra):
        cfg = pc.yaml.safe_load(self.cfg_file.read_text(encoding="utf-8")) or {}
        merged = pc.merge(cfg, extra)
        self.cfg_file.write_text(pc.yaml.safe_dump(merged), encoding="utf-8")

    def test_a_list_ref_is_checked_without_every_target_file(self):
        (self.reg / "facts.yaml").unlink()
        self.append("questions", "  - {id: Q-099, text: x, updates: [REQ-999]}")
        code, out, _ = run_render(self.root, "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("questions Q-099: updates 'REQ-999' is not an id in", out)

    def test_acme_validates_with_the_optional_registers(self):
        code, out, _ = run_render(self.root, "--check")
        self.assertEqual(code, 0, out)
        for v in ("requirements.md", "tests.md", "environments.md", "permissions.md", "facts.md", "lessons.md", "benefits.md", "stakeholders.md", "vendors.md", "raci.md", "questions.md"):
            self.assertTrue((self.views / v).exists(), f"missing view {v}")

    def test_ids_use_the_prefixes(self):
        # every Acme entry matches its register's prefix; an entry with a bad id gives an error naming the expected form
        for name, prefix in (("requirements", "REQ"), ("tests", "TST"), ("environments", "ENV"), ("permissions", "PERM"), ("facts", "FACT"), ("lessons", "LL"), ("benefits", "BEN"), ("stakeholders", "STK"), ("vendors", "VND"), ("raci", "RACI"), ("questions", "Q")):
            path = self.reg / f"{name}.yaml"
            original = path.read_text(encoding="utf-8")
            entries = pc.yaml.safe_load(original)[name]
            self.assertTrue(entries and all(e["id"].startswith(prefix + "-") for e in entries), name)
            first = [ln for ln in original.splitlines() if ln.startswith("  - ")][0]
            self.append(name, first.replace(f"id: {prefix}-001,", f"id: {prefix}-x,"))
            code, out, _ = run_render(self.root)
            self.assertEqual(code, 1, name)
            self.assertIn(f"id must look like {prefix}-001", out)
            path.write_text(original, encoding="utf-8")

    def test_starter_files_validate_once_copied(self):
        empty_dir = Path(tempfile.mkdtemp()) / "demo"
        empty_dir.mkdir()
        try:
            self.assertEqual(run_setup(empty_dir, "--name", "Demo")[0], 0)
            for f in ("requirements", "tests", "environments", "permissions", "facts", "lessons", "benefits", "stakeholders", "vendors", "raci", "questions"):
                shutil.copy(pc.SKILL / "assets/starter/optional-registers" / f"{f}.yaml", empty_dir / "pmo/registers" / f"{f}.yaml")
            code, out, _ = run_render(empty_dir)
            self.assertEqual(code, 0, out)
            code, out, _ = run_render(empty_dir, "--check")
            self.assertEqual(code, 0, out)
        finally:
            shutil.rmtree(empty_dir.parent)

    def test_permission_role_must_be_in_domain_roles(self):
        self.append("permissions", '  - {id: PERM-099, resource: Profile, action: delete, roles: [owner], condition: "", source: src/auth.js, notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("roles 'owner' not in", out)

        # domain.roles: [] accepts any value
        self.write_config({"domain": {"roles": []}})
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)

    def test_permission_roles_map_keys_are_checked_and_conditions_are_text(self):
        self.append("permissions", '  - {id: PERM-099, resource: Profile, action: delete, roles: {owner: all}, condition: "", source: src/auth.js, notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("roles 'owner' not in", out)
        path = self.reg / "permissions.yaml"
        path.write_text(path.read_text(encoding="utf-8").replace("{owner: all}", "{admin: [a, b]}"), encoding="utf-8")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("roles 'admin' must map to text", out)

    def test_permissions_view_has_one_column_per_role(self):
        self.append("permissions", '  - {id: PERM-099, resource: Order, action: view, roles: [viewer], condition: "", source: "", notes: "", origin: stated}')  # a plain list still works
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)
        view = (self.views / "permissions.md").read_text(encoding="utf-8")
        self.assertIn("| id | resource | action | admin | editor | viewer | condition |", view)
        self.assertIn("| PERM-001 | Profile | view own | x | own profile only | own profile only |", view)
        self.assertIn("| PERM-099 | Order | view |  |  | x |", view)

    def test_fact_status_is_checked_and_outdated_is_closed(self):
        self.append("facts", '  - {id: FACT-099, item: x, value: y, owner: alice, status: stale, notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("status 'stale' not in ['active', 'outdated']", out)
        self.assertEqual(pc.load_config(self.root)["registers"]["facts"]["closed"], ["outdated"])

    def test_lesson_category_and_status_are_checked(self):
        path = self.reg / "lessons.yaml"
        original = path.read_text(encoding="utf-8")

        self.append("lessons", '  - {id: LL-099, phase: build, category: proces, summary: x, root_cause: y, recommendation: z, owner: alice, status: open, origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("category 'proces' not in", out)

        path.write_text(original, encoding="utf-8")
        self.append("lessons", '  - {id: LL-099, phase: build, category: process, summary: x, root_cause: y, recommendation: z, owner: alice, status: closed, origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("status 'closed' not in ['open', 'applied', 'dropped']", out)

        path.write_text(original, encoding="utf-8")
        self.append("lessons", '  - {id: LL-099, phase: build, category: process, summary: Default status check, root_cause: y, recommendation: z, owner: alice, origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("| LL-099 | build | process | Default status check | y | z | alice | open | stated |",
                      (self.views / "lessons.md").read_text(encoding="utf-8"))
        self.assertEqual(pc.load_config(self.root)["registers"]["lessons"]["closed"], ["applied", "dropped"])

    def test_benefit_kind_is_checked_and_status_defaults_to_planned(self):
        path = self.reg / "benefits.yaml"
        original = path.read_text(encoding="utf-8")
        self.append("benefits", "  - {id: BEN-099, title: x, kind: tim, owner: alice, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("kind 'tim' not in", out)
        path.write_text(original, encoding="utf-8")
        self.append("benefits", "  - {id: BEN-099, title: Defaulted, kind: time, owner: alice, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("| planned |", (self.views / "benefits.md").read_text(encoding="utf-8").split("BEN-099", 1)[1].splitlines()[0])

    def test_lesson_owner_must_be_in_the_roster(self):
        self.append("lessons", '  - {id: LL-099, phase: build, category: process, summary: x, root_cause: y, recommendation: z, owner: carol, status: open, origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("owner 'carol' is not in the roster", out)

    def test_duplicate_lesson_id_reports_summary_label(self):
        self.append("lessons", '  - {id: LL-001, phase: close, category: process, summary: Duplicate summary text, root_cause: y, recommendation: z, owner: alice, status: open, origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("duplicate id LL-001", out)
        self.assertIn('"Duplicate summary text"', out)

    def test_stakeholder_levels_status_and_owner_are_checked(self):
        path = self.reg / "stakeholders.yaml"
        original = path.read_text(encoding="utf-8")

        self.append("stakeholders", "  - {id: STK-099, name: Partner, org: Ext, role: Lead, influence: critical, interest: low, expectations: x, channel: Sync, cadence: monthly, owner: sam, status: active, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("influence 'critical' not in ['low', 'medium', 'high']", out)

        path.write_text(original, encoding="utf-8")
        self.append("stakeholders", "  - {id: STK-099, name: Partner, org: Ext, role: Lead, influence: high, interest: urgent, expectations: x, channel: Sync, cadence: monthly, owner: sam, status: active, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("interest 'urgent' not in ['low', 'medium', 'high']", out)

        path.write_text(original, encoding="utf-8")
        self.append("stakeholders", "  - {id: STK-099, name: Partner, org: Ext, role: Lead, influence: high, interest: low, expectations: x, channel: Sync, cadence: monthly, owner: carol, status: active, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("owner 'carol' is not in the roster", out)

        path.write_text(original, encoding="utf-8")
        self.append("stakeholders", "  - {id: STK-099, name: Partner, org: Ext, role: Lead, influence: high, interest: low, expectations: x, channel: Sync, cadence: monthly, owner: sam, status: archived, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("status 'archived' not in ['active', 'inactive']", out)

        path.write_text(original, encoding="utf-8")
        self.append("stakeholders", "  - {id: STK-099, name: Default status, org: Ext, role: Lead, influence: medium, interest: medium, expectations: x, channel: Sync, cadence: monthly, owner: sam, origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("| active |", (self.views / "stakeholders.md").read_text(encoding="utf-8").split("STK-099", 1)[1].splitlines()[0])
        self.assertEqual(pc.load_config(self.root)["registers"]["stakeholders"]["closed"], ["inactive"])

    def test_vendor_value_must_be_a_number_and_currency_needs_a_rate(self):
        path = self.reg / "vendors.yaml"
        original = path.read_text(encoding="utf-8")
        row = "  - {id: VND-099, vendor: Other Ltd, item: Hosting, owner: bob, %s, origin: stated}"
        for bad in ("value: lots", "value: true"):
            path.write_text(original, encoding="utf-8")
            self.append("vendors", row % bad)
            code, out, _ = run_render(self.root)
            self.assertEqual(code, 1, bad)
            self.assertIn("vendors VND-099: value", out)
            self.assertIn("must be a number", out)
        path.write_text(original, encoding="utf-8")
        self.append("vendors", row % "value: 99.5, currency: GBP")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("vendors VND-099: currency GBP has no rate", out)
        path.write_text(original, encoding="utf-8")
        self.append("vendors", row % "value: 99.5, currency: EUR")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)

    def test_raci_accountable_must_be_single_value_and_duplicate_id_reports_deliverable(self):
        path = self.reg / "raci.yaml"
        original = path.read_text(encoding="utf-8")

        self.append("raci", "  - {id: RACI-099, deliverable: Search API, responsible: [alice], accountable: [sam, bob], consulted: [], informed: [], notes: '', origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("accountable must be one value, not a list", out)

        path.write_text(original, encoding="utf-8")
        self.append("raci", "  - {id: RACI-001, deliverable: Duplicate deliverable text, responsible: [alice], accountable: sam, consulted: [], informed: [], notes: '', origin: stated}")
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("duplicate id RACI-001", out)
        self.assertIn('"Duplicate deliverable text"', out)

    def test_test_links_must_exist(self):
        # task: T-099 fails
        tests_path = self.reg / "tests.yaml"
        original = tests_path.read_text(encoding="utf-8")

        self.append("tests", '  - {id: TST-099, title: Bad task, kind: acceptance, requirement: null, task: T-099, issue: null, expected: ok, status: passed, run_on: 2026-03-06, owner: alice, evidence: "", notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("task 'T-099' is not an id in tasks", out)

        # requirement: REQ-009 fails
        tests_path.write_text(original, encoding="utf-8")
        self.append("tests", '  - {id: TST-099, title: Bad req, kind: acceptance, requirement: REQ-009, task: null, issue: null, expected: ok, status: passed, run_on: 2026-03-06, owner: alice, evidence: "", notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("requirement 'REQ-009' is not an id in requirements", out)

        # issue: I-009 fails
        tests_path.write_text(original, encoding="utf-8")
        self.append("tests", '  - {id: TST-099, title: Bad issue, kind: acceptance, requirement: null, task: null, issue: I-009, expected: ok, status: passed, run_on: 2026-03-06, owner: alice, evidence: "", notes: "", origin: stated}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("issue 'I-009' is not an id in issues", out)

    def test_task_tests_field_is_checked(self):
        tasks_path = self.reg / "tasks.yaml"
        original = tasks_path.read_text(encoding="utf-8")

        # tests: [TST-009] fails
        self.append("tasks", '  - {id: T-099, title: Bad test ref, team: platform, group: infra, priority: low, owner: alice, status: not-started, due: 2026-03-20, period: 2026-03, notes: "", tests: [TST-009]}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 1)
        self.assertIn("tests 'TST-009' is not an id in tests", out)

        # tests: [TST-001] passes
        tasks_path.write_text(original, encoding="utf-8")
        self.append("tasks", '  - {id: T-099, title: Good test ref, team: platform, group: infra, priority: low, owner: alice, status: not-started, due: 2026-03-20, period: 2026-03, notes: "", tests: [TST-001]}')
        code, out, _ = run_render(self.root)
        self.assertEqual(code, 0, out)

    def test_setup_does_not_create_the_optional_registers(self):
        empty_dir = Path(tempfile.mkdtemp()) / "demo"
        empty_dir.mkdir()
        try:
            code, out, err = run_setup(empty_dir, "--name", "Demo")
            self.assertEqual(code, 0, err)
            reg_dir = empty_dir / "pmo/registers"
            for f in ("requirements.yaml", "tests.yaml", "environments.yaml", "permissions.yaml", "facts.yaml", "lessons.yaml", "benefits.yaml", "stakeholders.yaml", "vendors.yaml", "raci.yaml", "questions.yaml"):
                self.assertFalse((reg_dir / f).exists(), f"{f} should not be created by setup")
            code, out, _ = run_render(empty_dir, "--check")
            self.assertEqual(code, 0, out)
        finally:
            shutil.rmtree(empty_dir.parent)

    def test_project_without_the_new_files_still_validates(self):
        for f in ("requirements.yaml", "tests.yaml", "environments.yaml", "permissions.yaml", "facts.yaml", "lessons.yaml", "benefits.yaml", "stakeholders.yaml", "vendors.yaml", "raci.yaml", "questions.yaml"):
            p = self.reg / f
            if p.exists():
                p.unlink()
        for v in ("requirements.md", "tests.md", "environments.md", "permissions.md", "facts.md", "lessons.md", "benefits.md", "stakeholders.md", "vendors.md", "raci.md", "questions.md"):
            p = self.views / v
            if p.exists():
                p.unlink()
        tasks_file = self.reg / "tasks.yaml"
        text = tasks_file.read_text(encoding="utf-8")
        text = text.replace(", tests: [TST-001]", "")
        tasks_file.write_text(text, encoding="utf-8")
        tasks_view = self.views / "tasks.md"
        if tasks_view.exists():
            vtext = tasks_view.read_text(encoding="utf-8")
            vtext = vtext.replace("\n\n**Done without a linked test:** none", "")
            tasks_view.write_text(vtext, encoding="utf-8")
        code, out, _ = run_render(self.root, "--check")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
