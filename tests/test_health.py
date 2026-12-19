"""Tests for scripts/health.py on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_health"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"


def run(project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "health.py"), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def tree_hash(root):
    return hashlib.sha256(b"".join(str(p.relative_to(root)).encode() + p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file())).hexdigest()


class Health(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def test_counts_on_acme_and_writes_nothing(self):
        before = tree_hash(self.root)
        code, out, _ = run(self.root, "--as-of", "2026-03-01")
        self.assertEqual(code, 0)
        for line in ("RAG: amber (task T-004 is blocked)", "Tasks: 3 open, 0 overdue, 2 blocked", "Actions: 1 open, 0 overdue",
                     "Milestones: 2 open, 0 overdue", "Issues open: 3, risks open: 1", "Stale documents: 0"):
            self.assertIn(line, out.splitlines())
        self.assertIn("tasks 4 (3)", out)
        self.assertLessEqual(len(out.splitlines()), 20)
        self.assertEqual(tree_hash(self.root), before)

    def test_missing_project_is_a_usage_error(self):
        self.assertEqual(run(self.root / "nope")[0], 2)

    def test_metrics_matches_summary_output(self):
        import datetime
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(SCRIPTS))
        import health
        import pmo_common as pc

        as_of = datetime.date(2026, 3, 1)
        cfg = pc.load_config(self.root)
        m = health.metrics(self.root, cfg, as_of)
        self.assertEqual(m["rag"], "amber")
        self.assertEqual(m["rag_reason"], "task T-004 is blocked")
        self.assertEqual((m["tasks_open"], m["tasks_overdue"], m["tasks_blocked"]), (3, 0, 2))
        self.assertEqual((m["actions_open"], m["actions_overdue"]), (1, 0))
        self.assertEqual((m["milestones_open"], m["milestones_overdue"]), (2, 0))
        self.assertEqual((m["issues_open"], m["risks_open"]), (3, 1))
        self.assertEqual(m["stale"], [])

        code, out, _ = run(self.root, "--as-of", "2026-03-01")
        self.assertEqual(code, 0)
        self.assertEqual(out.rstrip("\n"), health.summary(self.root, cfg, as_of))


if __name__ == "__main__":
    unittest.main()
