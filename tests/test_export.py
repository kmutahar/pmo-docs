"""Tests for scripts/export.py --csv and the .generated manifest, on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_export"""
import csv
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills/pmo-docs/scripts/export.py"


def run(project, *args):
    p = subprocess.run([sys.executable, str(SCRIPT), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


class ExportCsv(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        self.root = d / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.out = self.root / "pmo/exports"
        self.tasks = self.root / "pmo/registers/tasks.yaml"

    def rows(self, name="tasks.csv"):
        text = (self.out / name).read_bytes().decode("utf-8-sig")
        return list(csv.reader(io.StringIO(text, newline="")))

    def test_help_and_python_guard(self):
        p = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0)
        self.assertIn("--csv", p.stdout)

    def test_needs_a_format(self):
        self.assertEqual(run(self.root)[0], 2)
        self.assertEqual(run(self.root, "--xlsx", "--register", "tasks")[0], 2)

    def test_one_bom_csv_per_register_with_config_header(self):
        code, out, _ = run(self.root, "--csv")
        self.assertEqual(code, 0)
        raw = (self.out / "tasks.csv").read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf\xef\xbb\xbf"))
        rows = self.rows()
        self.assertEqual(rows[0][:3], ["id", "title", "wbs"])
        self.assertEqual(rows[1][0], "T-001")
        self.assertIn("pmo/exports/tasks.csv", out.splitlines())
        self.assertEqual(len(list(self.out.glob("*.csv"))), len(list((self.root / "pmo/registers").glob("*.yaml"))))

    def test_register_flag_writes_one_file(self):
        self.assertEqual(run(self.root, "--csv", "--register", "tasks")[0], 0)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), [".generated", "tasks.csv"])
        self.assertEqual(run(self.root, "--csv", "--register", "nope")[0], 2)

    def test_lists_stay_plain_text_not_markdown(self):
        self.tasks.write_text('tasks:\n  - {id: T-001, title: "a | b <i>", tests: [TS-1, TS-2], status: done}\n', encoding="utf-8")
        run(self.root, "--csv", "--register", "tasks")
        row = dict(zip(*self.rows()[:2]))
        self.assertEqual((row["title"], row["tests"]), ("a | b <i>", "TS-1, TS-2"))

    def test_arabic_round_trips_as_utf8(self):
        self.tasks.write_text('tasks:\n  - {id: T-001, title: "مراجعة الخطة", status: done}\n', encoding="utf-8")
        run(self.root, "--csv", "--register", "tasks")
        self.assertEqual(self.rows()[1][1], "مراجعة الخطة")

    def test_formula_text_gets_an_apostrophe_and_numbers_do_not(self):
        self.tasks.write_text('tasks:\n  - {id: T-001, title: "=HYPERLINK(1)", notes: "+1", wbs: "-2", owner: "@x", status: done}\n'
                              '  - {id: T-002, title: "\\t=x", status: done}\n', encoding="utf-8")
        run(self.root, "--csv", "--register", "tasks")
        r = dict(zip(*self.rows()[:2]))
        self.assertEqual((r["title"], r["notes"], r["wbs"], r["owner"]), ("'=HYPERLINK(1)", "'+1", "'-2", "'@x"))
        self.assertEqual(self.rows()[2][1], "'\t=x")
        run(self.root, "--csv", "--register", "budget")
        b = dict(zip(*self.rows("budget.csv")[:2]))
        self.assertEqual(b["low"], "100")

    def test_out_must_stay_inside_the_project(self):
        before = snapshot(self.root)
        for bad in ("../x", "/tmp/claude-export-x"):
            self.assertEqual(run(self.root, "--csv", "--out", bad)[0], 2)
        self.assertEqual(snapshot(self.root), before)
        outside = self.root.parent / "outside"
        outside.mkdir()
        (self.root / "link").symlink_to(outside)
        self.assertEqual(run(self.root, "--csv", "--out", "link/x")[0], 2)
        self.assertEqual(list(outside.iterdir()), [])

    def test_custom_out_and_config_exports_path(self):
        self.assertEqual(run(self.root, "--csv", "--register", "tasks", "--out", "pmo/sheets")[0], 0)
        self.assertTrue((self.root / "pmo/sheets/tasks.csv").is_file())
        cfg = self.root / "pmo/config.yaml"
        cfg.write_text(cfg.read_text(encoding="utf-8") + "\npaths:\n  exports: ../out\n", encoding="utf-8")
        self.assertEqual(run(self.root, "--csv")[0], 2)

    def test_registers_are_untouched(self):
        before = snapshot(self.root / "pmo/registers")
        run(self.root, "--csv")
        run(self.root, "--xlsx")
        self.assertEqual(snapshot(self.root / "pmo/registers"), before)

    # --- the manifest: the bug classes of the earlier contributor PRs ---

    def test_unlisted_file_is_never_overwritten_and_nothing_else_is_written(self):
        self.out.mkdir()
        (self.out / "tasks.csv").write_text("mine", encoding="utf-8")
        code, _, err = run(self.root, "--csv")
        self.assertEqual(code, 2)
        self.assertIn("not made by this script", err)
        self.assertEqual(snapshot(self.out), {"tasks.csv": b"mine"})

    def test_listed_file_is_overwritten_and_other_files_survive(self):
        run(self.root, "--csv", "--register", "tasks")
        (self.out / "notes.txt").write_text("keep", encoding="utf-8")
        self.tasks.write_text('tasks:\n  - {id: T-009, title: new, status: done}\n', encoding="utf-8")
        self.assertEqual(run(self.root, "--csv", "--register", "tasks")[0], 0)
        self.assertEqual(self.rows()[1][0], "T-009")
        self.assertEqual((self.out / "notes.txt").read_text(encoding="utf-8"), "keep")
        self.assertNotIn("notes.txt", (self.out / ".generated").read_text(encoding="utf-8"))

    def test_manifest_keeps_entries_across_runs(self):
        run(self.root, "--csv", "--register", "tasks")
        run(self.root, "--csv", "--register", "risks")
        run(self.root, "--xlsx")
        self.assertEqual(sorted((self.out / ".generated").read_text(encoding="utf-8").split()), ["risks.csv", "tasks.csv", "workbook.xlsx"])
        run(self.root, "--csv", "--register", "tasks")
        self.assertEqual(len((self.out / ".generated").read_text(encoding="utf-8").split()), 3)

    def test_unsafe_manifest_entries_are_refused(self):
        self.out.mkdir()
        secret = self.root.parent / "secret.csv"
        secret.write_text("keep", encoding="utf-8")
        for bad in ("../../../secret.csv", "sub/tasks.csv", "a\\b.csv", "..", "/etc/passwd"):
            (self.out / ".generated").write_text(f"{bad}\n", encoding="utf-8")
            before = snapshot(self.out)
            code, _, err = run(self.root, "--csv", "--register", "tasks")
            self.assertEqual(code, 2, bad)
            self.assertIn("unsafe entry", err)
            self.assertEqual(snapshot(self.out), before)
        self.assertEqual(secret.read_text(encoding="utf-8"), "keep")

    def test_symlinks_are_refused(self):
        self.out.mkdir()
        target = self.root.parent / "target.csv"
        target.write_text("keep", encoding="utf-8")
        (self.out / "tasks.csv").symlink_to(target)
        (self.out / ".generated").write_text("tasks.csv\n", encoding="utf-8")
        self.assertEqual(run(self.root, "--csv", "--register", "tasks")[0], 2)
        self.assertEqual(target.read_text(encoding="utf-8"), "keep")
        (self.out / ".generated").unlink()
        (self.out / ".generated").symlink_to(target)
        self.assertEqual(run(self.root, "--csv", "--register", "risks")[0], 2)
        self.assertEqual(target.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
