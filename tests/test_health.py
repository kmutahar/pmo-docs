"""Tests for scripts/health.py on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_health"""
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
        shutil.copytree(REPO / "examples/acme", self.root)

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


if __name__ == "__main__":
    unittest.main()
