"""Tests for task `depends_on` and `dependency`: the cycle check and the overdue blocked table. Run from the repo root: python3 -m unittest tests.test_task_depends_on"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
ACME = REPO / "examples/acme"


def run(script, project, *args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), "--project", str(project), *args], capture_output=True, text=True)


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


if __name__ == "__main__":
    unittest.main()
