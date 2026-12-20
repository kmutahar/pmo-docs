"""Invariant tests on both Acme fixtures (tests/fixtures/acme and examples/acme) plus coverage tests for expanded examples/acme. Run from the repo root: python3 -m unittest tests.test_acme_fixtures"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
FIXTURES = (
    ("frozen", REPO / "tests/fixtures/acme"),
    ("example", REPO / "examples/acme"),
)


def run_script(script, root, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--project", str(root), *args],
        capture_output=True, text=True, encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


class AcmeFixtureInvariants(unittest.TestCase):
    def test_both_acme_fixtures_pass_all_checks(self):
        plugin_version = json.loads((REPO / "skills/pmo-docs/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        with tempfile.TemporaryDirectory() as td:
            for label, src in FIXTURES:
                with self.subTest(fixture=label):
                    root = Path(td) / label
                    shutil.copytree(src, root)

                    cfg = (root / "pmo/config.yaml").read_text(encoding="utf-8")
                    self.assertIn(f'skill_version: "{plugin_version}"', cfg, f"{label} skill_version does not match plugin.json ({plugin_version})")

                    code, out, err = run_script("render_views.py", root, "--check")
                    self.assertEqual(code, 0, f"{label} render_views --check:\n{out}\n{err}")

                    code, out, err = run_script("structure_check.py", root)
                    self.assertEqual(code, 0, f"{label} structure_check:\n{out}\n{err}")

                    code, out, err = run_script("docs_audit.py", root, "--as-of", "2026-03-15")
                    self.assertEqual(code, 0, f"{label} docs_audit:\n{out}\n{err}")

                    for trans in sorted((root / "pmo/documents").glob("*.ar.md")):
                        code, out, err = run_script("parity_check.py", root, str(trans))
                        self.assertEqual(code, 0, f"{label} parity_check {trans.name}:\n{out}\n{err}")


class ExpandedExampleAcmeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)

    def test_example_acme_has_clean_quoting_and_house_rules(self):
        self.assertTrue((self.root / "pmo/house-rules.md").is_file())
        code, out, err = run_script("render_views.py", self.root, "--check")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("old quoting", err)

    def test_example_acme_covers_expanded_register_cases(self):
        # Proposed entries, dropped task, WBS, estimate_days, superseded decision, vendor-linked budget
        code, out, err = run_script("query.py", self.root, "--register", "tasks", "--status", "dropped")
        self.assertEqual(code, 0, err)
        self.assertIn("T-007", out)

        code, out, err = run_script("generate.py", self.root, "scope-wbs", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("1.1", out)
        self.assertIn("GL-003", out)

        code, out, err = run_script("generate.py", self.root, "capacity-plan", "2026-04", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("Dana Example", out)

        code, out, err = run_script("generate.py", self.root, "budget-report", "2026-03", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("B-004", out)


if __name__ == "__main__":
    unittest.main()
