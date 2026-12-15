"""Optional `subproject` field on tasks, requirements and issues."""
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

ACME = ROOT / "examples" / "acme"
REGS = ("tasks", "requirements", "issues")


class SubprojectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)
        self.data, _ = rv.read_registers(self.root, self.cfg)

    def errors(self, reg="tasks"):
        return rv.validate(self.data, self.cfg, root=self.root)

    def test_default_fields(self):
        for reg in REGS:
            self.assertIn("subproject", self.cfg["registers"][reg]["fields"], reg)
            self.assertEqual("subprojects", self.cfg["registers"][reg]["enums"]["subproject"], reg)

    def test_acme_validates_and_views_match(self):
        self.assertEqual([], self.errors())
        for name, text in rv.render(self.data, self.cfg).items():
            self.assertEqual(text, (self.root / "pmo" / "views" / name).read_text(encoding="utf-8"), name)

    def test_rejects_value_when_subprojects_empty(self):
        self.data["tasks"][0]["subproject"] = "api"
        errs = self.errors()
        self.assertTrue(any("`subprojects` in the config is empty" in e for e in errs), errs)

    def test_validates_listed_ids(self):
        self.cfg["subprojects"] = {"api": {}, "web": {}}
        self.data["tasks"][0]["subproject"] = "api"
        self.assertEqual([], self.errors())
        self.data["tasks"][0]["subproject"] = "mobile"
        self.assertTrue(any("subproject 'mobile' not in" in e for e in self.errors()))

    def test_column_hidden_until_used_then_summary(self):
        self.cfg["subprojects"] = {"api": {}, "web": {}}
        for reg in REGS:
            view = self.cfg["registers"][reg]["view"]
            self.assertNotIn("subproject", rv.render(self.data, self.cfg)[view], reg)
            self.data[reg][0]["subproject"] = "api"
            self.assertIn("subproject", rv.render(self.data, self.cfg)[view], reg)
        self.assertIn("## By sub-project", rv.render(self.data, self.cfg)[self.cfg["registers"]["tasks"]["view"]])


if __name__ == "__main__":
    unittest.main()
