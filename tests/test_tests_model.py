"""Richer `tests` entries: scenario, priority, related_tasks, view_tests, test-acceptance v2."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "pmo-docs" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "pmo-docs" / "scripts" / "_vendor"))

import pmo_common as pc  # noqa: E402
import render_views as rv  # noqa: E402

ACME = ROOT / "tests" / "fixtures" / "acme"


class TestsModelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)
        self.data, self.errs = rv.read_registers(self.root, self.cfg)

    def errors(self):
        return self.errs + rv.validate(self.data, self.cfg, root=self.root)

    def view(self):
        return rv.render(self.data, self.cfg)["tests.md"]

    def test_acme_validates_and_views_match(self):
        self.assertEqual([], self.errors())
        for name, text in rv.render(self.data, self.cfg).items():
            self.assertEqual(text, (self.root / "pmo" / "views" / name).read_text(encoding="utf-8"), name)
        for col in ("scenario", "priority", "related_tasks"):
            self.assertNotIn(col, self.view().split("\n\n")[2].split("\n")[0])
        self.assertNotIn("## By priority", self.view())
        self.assertNotIn("## Regression pack", self.view())

    def test_new_fields_enums_refs(self):
        t = self.data["tests"][0]
        t.update(scenario="login works", priority="high", related_tasks=[self.data["tasks"][0]["id"]], kind="e2e")
        self.assertEqual([], self.errors())
        t["priority"] = "urgent"
        self.assertTrue(any("priority" in e for e in self.errors()))
        t["priority"] = "high"
        t["related_tasks"] = ["T-999"]
        self.assertTrue(any("T-999" in e for e in self.errors()))

    def test_linked_tests_reads_related_tasks(self):
        tid = self.data["tasks"][-1]["id"]
        t = self.data["tests"][0]
        before = rv.linked_tests(self.data, tid)
        t["related_tasks"] = [tid]
        self.assertIn(t["id"], rv.linked_tests(self.data, tid))
        self.assertEqual(sorted(set(before) | {t["id"]}, key=lambda x: (pc.id_num(x), str(x))), rv.linked_tests(self.data, tid))

    def test_view_priority_and_regression(self):
        a, b = self.data["tests"][:2]
        a.update(priority="high", regression=True)
        b["priority"] = "low"
        text = self.view()
        self.assertIn("priority", text.split("\n\n")[2].split("\n")[0])
        self.assertIn("## By priority", text)
        self.assertIn("## Regression pack", text)
        self.assertLess(text.index("| high "), text.index("| low "))

    def doc(self, version, cols="| ID | Test | Kind | Priority | Requirement | Expected | Status | Run on |\n|---|---|---|---|---|---|---|---|\n| TST-001 | Login | e2e | high | REQ-001 | Login works | passed | 2026-03-10 |"):
        head = f'---\ntitle: "Test acceptance - Acme"\ntype: test-acceptance\nproject: "Acme"\nmanager: "Sam"\nperiod: "2026-03"\ntemplate_version: {version}\nstatus: draft\nlast_updated: "2026-03-15"\n---\n\n'
        return head + f"""# Test acceptance - Acme

**Period:** 2026-03

## Scope
Round 1.

## Test environment
| ID | Environment | Location | Branch |
|---|---|---|---|
| ENV-001 | Staging | https://staging.example.com | main |

## Test cases
{cols}

## Results
**Results:** 1 passed, 0 failed, 0 blocked, 0 not run. 0 skipped.

## Requirements coverage
| Requirement | Title | Tests | Status |
|---|---|---|---|
| REQ-001 | Login | TST-001 | covered |

## Acceptance sign-off
| Role | Name | Decision | Date |
|---|---|---|---|
| QA | Bob | not set | not set |

## Open questions
- None
"""

    def test_acceptance_template_v2_passes_v1_warns(self):
        import structure_check as sc
        tpl = (ROOT / "skills" / "pmo-docs" / "assets" / "templates" / "test-acceptance.md").read_text(encoding="utf-8")
        self.assertIn("template_version: 2", tpl)
        self.assertIn("| Priority |", tpl)
        errors, warns = sc.check(self.root, self.cfg, self.doc(2))[:2]
        self.assertEqual((errors, warns), ([], []))
        v1_cols = "| ID | Test | Kind | Requirement | Expected | Status | Run on |\n|---|---|---|---|---|---|---|\n| TST-001 | Login | e2e | REQ-001 | Login works | passed | 2026-03-10 |"
        errors, warns = sc.check(self.root, self.cfg, self.doc(1, cols=v1_cols))[:2]
        self.assertEqual(errors, [])
        self.assertTrue(any("template_version" in w for w in warns))
        self.assertTrue(any("table columns" in w for w in warns))
        errors, _ = sc.check(self.root, self.cfg, self.doc(2, cols=v1_cols))[:2]
        self.assertTrue(any("table columns" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
