"""Optional `tags` field on id-bearing registers."""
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


class TagsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)
        self.cfg = pc.load_config(self.root)

    def errors(self, tags, reg="tasks"):
        data, errs = rv.read_registers(self.root, self.cfg)
        data[reg][0]["tags"] = tags
        return errs + rv.validate(data, self.cfg, root=self.root)

    def test_every_id_register_has_tags(self):
        for name, reg in self.cfg["registers"].items():
            self.assertEqual("tags" in reg["fields"], name not in ("roster", "capacity"), name)

    def test_acme_validates_and_views_match(self):
        data, errs = rv.read_registers(self.root, self.cfg)
        self.assertEqual([], errs + rv.validate(data, self.cfg, root=self.root))
        for name, text in rv.render(data, self.cfg).items():
            self.assertEqual(text, (self.root / "pmo" / "views" / name).read_text(encoding="utf-8"), name)

    def test_valid_tags(self):
        for reg in ("tasks", "risks", "budget", "goals"):
            self.assertEqual([], self.errors(["api", "q3-2", "9x"], reg))

    def test_bad_tags_rejected(self):
        for bad, word in ((["API"], "tag 'API'"), (["a b"], "tag 'a b'"), (["-x"], "tag '-x'"), ([1], "tag 1"),
                          (["a", "a"], "duplicate"), ("api", "must be a list")):
            errs = self.errors(bad)
            self.assertTrue(any(word in e for e in errs), (bad, errs))

    def test_column_hidden_until_used(self):
        data, _ = rv.read_registers(self.root, self.cfg)
        for reg in ("tasks", "risks", "budget", "goals", "decisions"):
            view = self.cfg["registers"][reg]["view"]
            self.assertNotIn("| tags ", rv.render(data, self.cfg)[view], reg)
            data[reg][0]["tags"] = ["api"]
            self.assertIn("| tags ", rv.render(data, self.cfg)[view], reg)


if __name__ == "__main__":
    unittest.main()
