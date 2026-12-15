"""Tests for the gate-review, exception-report and acceptance-certificate generators on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_gate_docs"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def tool(name, project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


class TestGateDocs(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def gen(self, *args):
        code, out, err = tool("generate.py", self.root, *args, "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        return out

    def test_gate_review_numbers(self):
        out = self.gen("gate-review", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("**Stage dates:** 2026-03-01 to 2026-03-31", out)
        self.assertIn("| Milestones due in the stage | 1 (0 closed, 1 open) |", out)
        self.assertIn("| Tasks due in the stage | 3 (1 closed, 2 open) |", out)  # T-001, T-002, T-003 are due in March; T-004 is due in April
        self.assertIn("| Budget approved | 150 USD |", out)
        self.assertIn("| Budget actual | 120 USD |", out)
        self.assertIn("| `M-001` | Staging ready | 2026-03-20 | Staging passes smoke tests | in-progress |", out)
        self.assertIn("| `R-001` | Vendor delay |", out)
        self.assertNotIn("R-002", out)  # closed risk
        self.assertNotIn("I-004", out)  # resolved issue
        self.assertIn("| | | | |", out)  # the Decision row stays empty
        self.assertEqual(self.gen("gate-review", "--milestone", "M-002", "--from", "2026-03-21").count("`M-002`"), 2)

    def test_gate_review_needs_a_window(self):
        code, _, err = tool("generate.py", self.root, "gate-review", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("gate-review needs a window", err)
        code, _, err = tool("generate.py", self.root, "status-report", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout")
        self.assertEqual(code, 2)

    def test_exception_report_numbers(self):
        out = self.gen("exception-report")
        self.assertIn("| Open tasks | 3 |", out)  # T-001, T-002, T-004; T-003 is done
        self.assertIn("| Open tasks past their due date | 1: `T-001` |", out)
        self.assertIn("| Open risks | 1 |", out)
        self.assertIn("| Open issues | 3 |", out)
        self.assertIn("| Open change requests | 1 |", out)  # CR-001 proposed; CR-002 approved
        self.assertIn("| Budget approved | 150 USD |", out)
        self.assertIn("| Budget forecast | 152.4 USD |", out)  # B-001 actual 120 + B-003 30 EUR at the project rate
        self.assertIn("| Forecast minus approved | 2.4 USD |", out)
        self.assertIn("| | | |", out)

    def test_acceptance_certificate_numbers(self):
        out = self.gen("acceptance-certificate")
        self.assertIn("**Goals accepted:** 1 of 2", out)
        self.assertIn("| `GL-001` | Launch portal beta | Beta site | Ten users sign in | Sam Example | not accepted | in-progress |", out)
        self.assertIn("| `GL-002` | Publish user guide | Guide | Guide reviewed | Sam Example | 2026-03-01 | done |", out)
        self.assertIn("| | | | |", out)
        code, _, err = tool("generate.py", self.root, "acceptance-certificate", "--as-of", "2026-03-15", "--stdout")
        self.assertIn("note: 1 of 2 goals have no `accepted_on` date", err)


if __name__ == "__main__":
    unittest.main()
