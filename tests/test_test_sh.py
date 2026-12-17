"""Tests dev/test.sh (CLI args, non-TTY output, TTY progress redraws, and failure reporting).
Run from the repo root: python3 -m unittest tests.test_test_sh
"""
import os
import pty
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestRunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "dev").mkdir()
        (self.tmp / "tests").mkdir()
        shutil.copy(ROOT / "dev/test.sh", self.tmp / "dev/test.sh")

    def write_stub(self, name: str, body: str) -> None:
        (self.tmp / "tests" / f"{name}.py").write_text(body, encoding="utf-8")

    def run_sh(self, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(
            ["bash", "dev/test.sh", *args],
            cwd=self.tmp,
            env=env,
            text=True,
            capture_output=True,
            stdin=subprocess.DEVNULL,
        )

    def run_pty(self) -> tuple[int, str]:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TERM": "xterm-256color"}
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.tmp)
            os.execvpe("bash", ["bash", "dev/test.sh"], env)
        out = b""
        while True:
            try:
                data = os.read(fd, 4096)
            except OSError:  # slave closed on Linux
                break
            if not data:
                break
            out += data
        os.close(fd)
        _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), out.decode("utf-8", "replace")

    def test_help_and_unknown_flag(self):
        r = self.run_sh("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Usage: bash dev/test.sh", r.stdout)

        bad = self.run_sh("--bogus")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("Usage: bash dev/test.sh", bad.stderr)

    def test_non_tty_passing_run(self):
        self.write_stub(
            "test_one",
            "import unittest\nclass A(unittest.TestCase):\n    def test_a(self):\n        pass\n",
        )
        self.write_stub(
            "test_two",
            "import unittest\nclass B(unittest.TestCase):\n    def test_b1(self):\n        pass\n    def test_b2(self):\n        pass\n",
        )
        r = self.run_sh()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Running 2 test files", r.stdout)
        self.assertIn("[1/2] ok", r.stdout)
        self.assertIn("[2/2] ok", r.stdout)
        self.assertIn("all 2 test files passed (3 tests)", r.stdout)
        self.assertNotIn("\x1b[", r.stdout)

    def test_tty_passing_run_shows_live_progress(self):
        self.write_stub(
            "test_fast",
            "import unittest\nclass Fast(unittest.TestCase):\n    def test_ok(self):\n        pass\n",
        )
        self.write_stub(
            "test_slow",
            "import time, unittest\nclass Slow(unittest.TestCase):\n    def test_ok(self):\n        time.sleep(0.35)\n",
        )
        code, out = self.run_pty()
        self.assertEqual(code, 0, out)
        self.assertIn("\r\x1b[K", out)
        self.assertIn("all 2 test files passed (2 tests)", out)

    def test_failing_run_reports_failure(self):
        self.write_stub(
            "test_ok",
            "import unittest\nclass Ok(unittest.TestCase):\n    def test_ok(self):\n        pass\n",
        )
        self.write_stub(
            "test_fail",
            'import unittest\nclass Bad(unittest.TestCase):\n    def test_bad(self):\n        self.fail("boom-marker")\n',
        )
        r = self.run_sh()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAIL tests.test_fail", r.stdout)
        self.assertIn("boom-marker", r.stdout)
        self.assertIn("1 of 2 test files failed", r.stdout)

    def test_slow_list_skips_missing_and_runs_each_file_once(self):
        stub = "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
        self.write_stub("test_aaa", stub)
        self.write_stub("test_publish", stub)
        r = self.run_sh()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.count("tests.test_publish"), 1)
        self.assertEqual(r.stdout.count("tests.test_aaa"), 1)
        self.assertIn("all 2 test files passed (2 tests)", r.stdout)
