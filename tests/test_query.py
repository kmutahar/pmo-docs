"""Tests for scripts/query.py on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_query"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/pmo-docs/scripts/query.py"
FAKE = "import runpy, sys; sys.version_info = (3, 9, 0, 'final', 0); runpy.run_path(sys.argv[1], run_name='__main__')"
AS_OF = ("--as-of", "2026-03-15")


def snapshot(d):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob("*")) if p.is_file()}


class Query(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.d = self.tmp / "acme"
        shutil.copytree(ROOT / "tests/fixtures/acme", self.d)

    def run_q(self, *args, code=0):
        p = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.d), *args], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout if code == 0 else p.stderr

    def ids(self, *args):
        return self.run_q(*args, "--format", "ids", *AS_OF).split()

    def test_help_and_python_guard(self):
        self.assertIn("Exit codes", self.run_q("--help"))
        p = subprocess.run([sys.executable, "-c", FAKE, str(SCRIPT), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertIn("needs Python 3.10 or newer (this is 3.9)", p.stderr)

    def test_blocked_matches_overdue_report(self):
        # status blocked (T-004) and waiting on an open task or dependency (T-002), as overdue.py lists them
        self.assertEqual(self.ids("--register", "tasks", "--blocked"), ["T-002", "T-004"])
        report = subprocess.run([sys.executable, str(ROOT / "skills/pmo-docs/scripts/overdue.py"), "--project", str(self.d), *AS_OF],
                                capture_output=True, text=True, encoding="utf-8").stdout
        blocked = report.split("## Blocked tasks")[1].split("## ")[0]
        self.assertTrue(all(i in blocked for i in ("T-002", "T-004")))

    def test_overdue_open_closed_status(self):
        self.assertEqual(self.ids("--register", "tasks", "--overdue"), ["T-001"])
        self.assertIn("T-001", self.ids("--register", "tasks", "--open"))
        closed = self.ids("--register", "tasks", "--closed")
        self.assertFalse(set(closed) & set(self.ids("--register", "tasks", "--open")))
        self.assertEqual(self.ids("--register", "tasks", "--status", "blocked"), ["T-004"])

    def test_owner_priority_period_goal(self):
        self.assertEqual(self.ids("--register", "tasks", "--owner", "bob"), ["T-002", "T-004"])
        self.assertEqual(self.ids("--register", "tasks", "--goal", "GL-002"), ["T-003"])
        self.assertIn("T-001", self.ids("--register", "tasks", "--period", "2026-03"))
        self.assertEqual(self.ids("--register", "tasks", "--priority", "high", "--overdue"), ["T-001"])
        self.assertEqual(self.ids("--register", "tasks", "--owner", "alice", "--blocked"), [])  # AND of filters
        self.assertEqual(self.ids("--register", "tasks", "--period", "no-such-period"), [])
        self.assertEqual(self.ids("--register", "tasks", "--goal", "GL-999"), [])

    def test_tag_and_subproject(self):
        f = self.d / "pmo/registers/tasks.yaml"
        text = f.read_text(encoding="utf-8")
        f.write_text(text.replace("{id: T-001, ", "{id: T-001, tags: [infra, urgent], subproject: web, ", 1), encoding="utf-8")
        self.assertEqual(self.ids("--register", "tasks", "--tag", "infra"), ["T-001"])
        self.assertEqual(self.ids("--register", "tasks", "--tag", "nope"), [])
        self.assertEqual(self.ids("--register", "tasks", "--subproject", "web"), ["T-001"])

    def test_all_skips_registers_lacking_the_field(self):
        ids = self.ids("--all", "--overdue")
        self.assertIn("T-001", ids)
        self.assertTrue(any(i.startswith("ACT-") for i in ids))
        self.assertEqual(self.ids("--all", "--blocked"), ["T-002", "T-004"])

    def test_table_escapes_text(self):
        f = self.d / "pmo/registers/tasks.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace("Set up staging server", "a | b <x>", 1), encoding="utf-8")
        out = self.run_q("--register", "tasks", "--overdue", *AS_OF)
        self.assertIn("a \\| b &lt;x>", out)
        self.assertTrue(out.startswith("| Register | ID | Title |"))

    def test_errors(self):
        self.assertIn("unknown register", self.run_q("--register", "nope", code=2))
        self.assertIn("no field", self.run_q("--register", "roster", "--owner", "bob", code=2))
        self.assertIn("--blocked applies to the tasks", self.run_q("--register", "risks", "--blocked", code=2))
        self.assertIn("exactly one", self.run_q("--owner", "bob", code=2))
        self.assertIn("--open and --closed", self.run_q("--register", "tasks", "--open", "--closed", code=2))
        self.assertIn("--as-of", self.run_q("--register", "tasks", "--as-of", "20260301", code=2))
        # --all exits 2 when no register in config supports all given filters
        cfg = self.d / "pmo/config.yaml"
        cfg.write_text(cfg.read_text(encoding="utf-8") + "\nregisters:\n  tasks:\n    fields: [id, title, owner, status, due]\n", encoding="utf-8")
        self.assertIn("no register", self.run_q("--all", "--blocked", "--priority", "high", code=2))

    def test_writes_nothing(self):
        before = snapshot(self.tmp)
        self.run_q("--all", "--overdue", *AS_OF)
        self.run_q("--register", "tasks", "--blocked", "--format", "ids")
        self.assertEqual(snapshot(self.tmp), before)


if __name__ == "__main__":
    unittest.main()
