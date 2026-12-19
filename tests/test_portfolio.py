"""Tests for scripts/portfolio.py on temp copies of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_portfolio"""
import datetime
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import health  # noqa: E402
import pmo_common as pc  # noqa: E402
import setup as pmo_setup  # noqa: E402

FAKE_PY39 = "import runpy, sys; sys.version_info = (3, 9, 0, 'final', 0); runpy.run_path(sys.argv[1], run_name='__main__')"


def run(*args):
    p = subprocess.run([sys.executable, str(SCRIPTS / "portfolio.py"), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def tree_hash(root):
    return hashlib.sha256(b"".join(str(p.relative_to(root)).encode() + p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file())).hexdigest()


class Portfolio(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.alpha = self.tmp / "alpha"
        self.beta = self.tmp / "beta"
        shutil.copytree(REPO / "tests/fixtures/acme", self.alpha)
        shutil.copytree(REPO / "tests/fixtures/acme", self.beta)

        # Put beta in a distinct state: closing stage, red RAG (overdue top-priority task),
        # 2 open high/critical risks (plus 1 open low risk not counted), M-001 closed so M-002 is next,
        # and 1 stale finished document.
        cfg_path = self.beta / "pmo/config.yaml"
        cfg_text = cfg_path.read_text(encoding="utf-8")
        cfg_text = cfg_text.replace("name: Acme Portal", "name: Beta Platform\n  stage: closing")
        cfg_path.write_text(cfg_text, encoding="utf-8")

        tasks_path = self.beta / "pmo/registers/tasks.yaml"
        tasks_path.write_text(
            tasks_path.read_text(encoding="utf-8").replace("due: 2026-03-10", "due: 2026-02-20"),
            encoding="utf-8",
        )

        risks_path = self.beta / "pmo/registers/risks.yaml"
        risks_path.write_text(
            risks_path.read_text(encoding="utf-8")
            + '  - {id: R-003, title: "API limit", description: "Rate limit", probability: high, impact: medium, owner: bob, mitigation: "Cache", status: open, origin: stated, raised: 2026-02-15, closed: null}\n'
            + '  - {id: R-004, title: "Minor typo", description: "Low risk", probability: low, impact: low, owner: sam, mitigation: "Review", status: open, origin: stated, raised: 2026-02-15, closed: null}\n',
            encoding="utf-8",
        )

        ms_path = self.beta / "pmo/registers/milestones.yaml"
        ms_path.write_text(
            ms_path.read_text(encoding="utf-8").replace("id: M-001, title: Staging ready, period: 2026-03, due: 2026-03-20, status: in-progress",
                                                        "id: M-001, title: Staging ready, period: 2026-03, due: 2026-03-20, status: done"),
            encoding="utf-8",
        )

        cfg_beta = pc.load_config(self.beta)
        hashes = {}
        for reg in cfg_beta["doc_types"]["status-report"]["generated_from"]:
            p = self.beta / "pmo/registers" / f"{reg}.yaml"
            hashes[reg] = "00000000" if reg == "tasks" else hashlib.sha256(p.read_bytes()).hexdigest()[:8]
        hashes_yaml = ", ".join(f'{k}: "{v}"' for k, v in hashes.items())
        doc_path = self.beta / "pmo/documents/2026-03 - Status report.md"
        doc_text = doc_path.read_text(encoding="utf-8")
        doc_text = doc_text.replace("status: draft", "status: finished")
        doc_text = doc_text.replace('last_updated: "2026-03-15"', f'last_updated: "2026-03-15"\nsource_hashes: {{{hashes_yaml}}}')
        doc_path.write_text(doc_text, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_two_projects_every_column_and_read_only(self):
        before = tree_hash(self.tmp)
        as_of = datetime.date(2026, 3, 1)
        code, out, err = run("--projects", str(self.alpha), str(self.beta), "--as-of", "2026-03-01")
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        lines = out.splitlines()
        self.assertEqual(lines[0], "# Portfolio - as of 2026-03-01")
        self.assertEqual(
            lines[2],
            "| Project | Stage | RAG | Overdue tasks | Open high/critical risks | Next milestone | Stale documents |",
        )
        self.assertEqual(
            lines[4],
            "| Acme Portal | active | amber | 0 | 1 | `M-001` Staging ready (2026-03-20) | 0 |",
        )
        self.assertEqual(
            lines[5],
            "| Beta Platform | closing | red | 1 | 2 | `M-002` Beta launch (2026-04-30) | 1 |",
        )
        # Verify numbers match health.metrics() directly.
        ma = health.metrics(self.alpha, pc.load_config(self.alpha), as_of)
        mb = health.metrics(self.beta, pc.load_config(self.beta), as_of)
        self.assertEqual(ma["rag"], "amber")
        self.assertEqual(ma["tasks_overdue"], 0)
        self.assertEqual(len(ma["stale"]), 0)
        self.assertEqual(mb["rag"], "red")
        self.assertEqual(mb["tasks_overdue"], 1)
        self.assertEqual(len(mb["stale"]), 1)
        # File trees unchanged.
        self.assertEqual(tree_hash(self.tmp), before)

    def test_no_open_milestones_shows_none(self):
        (self.alpha / "pmo/registers/milestones.yaml").write_text("milestones: []\n", encoding="utf-8")
        code, out, err = run("--projects", str(self.alpha), "--as-of", "2026-03-01")
        self.assertEqual(code, 0, err)
        self.assertIn("| Acme Portal | active | amber | 0 | 1 | none | 0 |", out)

    def test_project_arg_accepted_and_not_read(self):
        not_a_project = self.tmp / "empty-dir"
        not_a_project.mkdir()
        code, out, err = run("--project", str(not_a_project), "--projects", str(self.alpha), "--as-of", "2026-03-01")
        self.assertEqual(code, 0, err)
        self.assertIn("Acme Portal", out)
        self.assertNotIn("empty-dir", out)

    def test_missing_and_invalid_folders_exit_2(self):
        code, _, err = run("--projects", str(self.tmp / "missing"))
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

        empty = self.tmp / "no-config"
        empty.mkdir()
        code, _, err = run("--projects", str(empty))
        self.assertEqual(code, 2)
        self.assertIn("pmo/config.yaml", err)

    def test_unreadable_register_names_its_project(self):
        for bad in ("risks: [\n", "wrong: []\n", "risks:\n  - just-text\n"):
            (self.beta / "pmo/registers/risks.yaml").write_text(bad, encoding="utf-8")
            code, out, err = run("--projects", str(self.alpha), str(self.beta))
            self.assertEqual((code, out), (2, ""), bad)
            self.assertIn(f"{self.beta}: a register is not readable", err)

    def test_help_and_python_version_guard(self):
        code, out, _ = run("--help")
        self.assertEqual(code, 0)
        self.assertIn("--projects", out)
        self.assertIn("--as-of", out)

        p = subprocess.run([sys.executable, "-c", FAKE_PY39, str(SCRIPTS / "portfolio.py"), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("needs Python 3.10 or newer (this is 3.9)", p.stderr)

    def test_not_pre_approved(self):
        fm, _ = pc.split_front_matter((pc.SKILL / "SKILL.md").read_text(encoding="utf-8"), strict=True)
        self.assertNotIn("portfolio.py", fm["allowed-tools"])
        self.assertNotIn("portfolio", pmo_setup.ALLOW_SCRIPTS)


if __name__ == "__main__":
    unittest.main()
