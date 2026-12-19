"""Optional `estimate_days` on tasks and the capacity-plan generator, on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_estimate_days"""
import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills" / "pmo-docs" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "pmo-docs" / "scripts" / "_vendor"))

import generate as gen  # noqa: E402
import pmo_common as pc  # noqa: E402
import render_views as rv  # noqa: E402

ACME = ROOT / "tests" / "fixtures" / "acme"


class EstimateDaysTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)

    def errors(self, value):
        data, errs = rv.read_registers(self.root, self.cfg)
        data["tasks"][0]["estimate_days"] = value
        return errs + rv.validate(data, self.cfg, root=self.root)

    def plan(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--project", str(self.root), "capacity-plan", "2026-03", "--stdout"])
        self.assertEqual(code, 0, err.getvalue())
        return out.getvalue(), err.getvalue()

    def estimate(self, **by_id):
        f = self.root / "pmo/registers/tasks.yaml"
        text = f.read_text(encoding="utf-8")
        for tid, days in by_id.items():
            text = text.replace("{id: %s," % tid.replace("_", "-"), "{id: %s, estimate_days: %s," % (tid.replace("_", "-"), days), 1)
        f.write_text(text, encoding="utf-8")

    def row(self, out, who):
        return next(l for l in out.splitlines() if l.startswith(f"| {who} |"))

    def test_positive_numbers_pass(self):
        for v in (1, 0.5, 12):
            self.assertEqual([], self.errors(v), v)

    def test_zero_negative_and_text_rejected(self):
        for v, word in ((0, "above 0"), (-2, "above 0"), ("3d", "must be a number"), (True, "must be a number")):
            self.assertTrue(any(word in e for e in self.errors(v)), v)

    def test_column_hidden_until_used(self):
        data, _ = rv.read_registers(self.root, self.cfg)
        self.assertNotIn("estimate_days", rv.render(data, self.cfg)["tasks.md"])
        data["tasks"][0]["estimate_days"] = 3
        self.assertIn("estimate_days", rv.render(data, self.cfg)["tasks.md"])

    def test_no_estimates_falls_back_to_counts(self):
        out, err = self.plan()
        self.assertNotIn("| Flag |", out)
        self.assertIn("| Alice Example | 20 | 2 | 18 | 1 | not provided | 0.06 | not provided |", out)
        self.assertIn("| Bob Example | 20 | 0 | 20 | 2 | not provided | 0.1 | not provided |", out)
        self.assertIn("note: Bob Example: 2 of 2 open tasks have no `estimate_days`", err)

    def test_full_estimates(self):
        self.estimate(T_001=9, T_002=4, T_004=6)
        out, err = self.plan()
        self.assertIn("| Alice Example | 20 | 2 | 18 | 1 | 9 | 0.06 | 50% |", out)
        self.assertIn("| Bob Example | 20 | 0 | 20 | 2 | 10 | 0.1 | 50% |", out)
        self.assertNotIn("no `estimate_days`", err)

    def test_mixed_estimates_sum_only_the_estimated_and_note_the_rest(self):
        self.estimate(T_002=4)
        out, err = self.plan()
        self.assertIn("| Bob Example | 20 | 0 | 20 | 2 | 4 | 0.1 | 20% |", out)
        self.assertIn("Bob Example: 1 of 2 open tasks have no `estimate_days`", err)

    def test_unassigned_row_and_closed_tasks_left_out(self):
        self.estimate(T_001=5, T_003=7)
        f = self.root / "pmo/registers/tasks.yaml"
        f.write_text(re.sub(r"(id: T-004,.*?), owner: bob", r"\1", f.read_text(encoding="utf-8")), encoding="utf-8")
        out, _ = self.plan()
        self.assertIn("| unassigned | not provided | not provided | not provided | 1 | not provided | not provided | not provided |", out)
        self.assertIn("| Alice Example | 20 | 2 | 18 | 1 | 5 |", out)  # done T-003 not counted

    def test_missing_capacity_is_not_invented(self):
        (self.root / "pmo/registers/capacity.yaml").write_text("", encoding="utf-8")
        out, _ = self.plan()
        self.assertIn("| Alice Example | not provided | not provided | not provided | 1 | not provided | not provided | not provided |", out)


if __name__ == "__main__":
    unittest.main()
