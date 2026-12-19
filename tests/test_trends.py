"""Tests for the Trend section of the status report (snapshot.trend). Run from the repo root: python3 -m unittest tests.test_trends"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"


def gen(root, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "generate.py"), "--project", str(root), "status-report", *args, "--stdout"],
                       capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout, p.stderr


def trend(out):
    return out[out.index("## Trend"):out.index("## Milestones")]


class Trend(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.snaps = self.root / "pmo/snapshots"
        self.snaps.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def snap(self, day, tasks, risks=None):
        entries = {"tasks": {f"T-{i}": s for i, s in enumerate(tasks)}, "risks": {f"R-{i}": s for i, s in enumerate(risks or [])}}
        (self.snaps / f"{day}.json").write_text(json.dumps({"date": day, "hashes": {}, "entries": entries}), encoding="utf-8")

    def test_no_snapshot_gives_one_none_row(self):
        code, out, err = gen(self.root, "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        self.assertIn("| None |", trend(out))

    def test_one_snapshot_gives_one_none_row(self):
        self.snap("2026-03-02", ["open"])
        _, out, _ = gen(self.root, "2026-03", "--as-of", "2026-03-15")
        self.assertIn("| None |", trend(out))
        self.assertNotIn("2026-03-02", trend(out))

    def test_two_snapshots_give_a_table(self):
        self.snap("2026-03-02", ["open", "open", "done"], ["open"])
        self.snap("2026-03-09", ["open", "done", "done"], ["closed"])
        self.snap("2026-04-01", ["done"])  # outside the month
        code, out, err = gen(self.root, "2026-03", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        t = trend(out)
        self.assertIn("| 2026-03-02 | done 1, open 2 | open 1 | not recorded | not recorded |", t)
        self.assertIn("| 2026-03-09 | done 2, open 1 | closed 1 | not recorded | not recorded |", t)
        self.assertNotIn("| None |", t)
        self.assertNotIn("2026-04-01", t)
        self.assertEqual(gen(self.root, "2026-03", "--as-of", "2026-03-15")[1], out)  # deterministic

    def test_weekly_looks_back_four_weeks_and_status_text_is_escaped(self):
        self.snap("2026-02-02", ["open"])  # older than four weeks
        self.snap("2026-02-23", ["a|b"])
        self.snap("2026-03-09", ["open"])
        code, out, err = gen(self.root, "--week", "--as-of", "2026-03-11")
        self.assertEqual(code, 0, err)
        t = trend(out)
        self.assertNotIn("2026-02-02", t)
        self.assertIn("a\\|b 1", t)

    def test_corrupt_snapshot_stops(self):
        self.snap("2026-03-02", ["open"])
        (self.snaps / "2026-03-09.json").write_text("{", encoding="utf-8")
        code, _, err = gen(self.root, "2026-03", "--as-of", "2026-03-15")
        self.assertNotEqual(code, 0)
        self.assertIn("corrupt snapshot", err)


if __name__ == "__main__":
    unittest.main()
