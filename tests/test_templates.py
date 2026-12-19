"""Tests for the default templates in skills/pmo-docs/assets/templates. Run from the repo root: python3 -m unittest tests.test_templates"""
import re
import shutil
import subprocess
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(SCRIPTS))
import pmo_common as pc  # noqa: E402
import structure_check as sc  # noqa: E402
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # child scripts must leave no __pycache__ either

TEMPLATES = REPO / "skills/pmo-docs/assets/templates"
CFG = pc.load_config(".", must_exist=False)
REQUIRED = {"title", "type", "project", "manager", "template_version", "status", "last_updated"}
FORBIDDEN = {"owner", "scope", "lang", "dir"}  # fix 20: manager, not owner; English only in v0.1
KINDS = {
    "required_cells": ("section", "columns"),
    "equal_count": ("rows_in", "headings_in", "level"),
    "listed_have_sections": ("listed_in", "sections_in", "level"),
    "listed_have_rows": ("listed_in", "register", "rows_in"),
    "raci": ("section",),
}
NAME_KEYS = ("section", "rows_in", "headings_in", "listed_in", "sections_in")


def present():
    return [(t, TEMPLATES / info["template"]) for t, info in CFG["doc_types"].items() if (TEMPLATES / info["template"]).exists()]


class Templates(unittest.TestCase):
    def test_all_doc_types_have_a_template(self):
        missing = [t for t, info in CFG["doc_types"].items() if not (TEMPLATES / info["template"]).exists()]
        self.assertEqual(missing, [])

    def test_no_stray_template_files(self):
        wanted = {info["template"] for info in CFG["doc_types"].values()}
        self.assertEqual({p.name for p in TEMPLATES.glob("*") if p.is_file()} - wanted, set())

    def test_front_matter(self):
        for t, f in present():
            with self.subTest(t):
                fm, _ = pc.split_front_matter(f.read_text(encoding="utf-8"), strict=True)
                self.assertGreaterEqual(set(fm), REQUIRED)
                self.assertEqual(set(fm) & FORBIDDEN, set())
                self.assertEqual(fm["type"], t)
                self.assertIsInstance(fm["template_version"], int)
                self.assertEqual(fm["status"], "draft")
                self.assertEqual(fm["project"], "{{project}}")
                self.assertEqual(fm["manager"], "{{manager}}")

    def test_checks_are_valid_and_name_real_sections(self):
        for t, f in present():
            with self.subTest(t):
                fm, body = pc.split_front_matter(f.read_text(encoding="utf-8"), strict=True)
                titles = {sc.norm(h) for _, h, _ in sc.sections(body)}
                for c in fm.get("checks") or []:
                    self.assertIn(c["kind"], KINDS)
                    for key in KINDS[c["kind"]]:
                        self.assertIn(key, c, c)
                    for key in NAME_KEYS:
                        if key in c:
                            self.assertIn(sc.norm(c[key]), titles, f"{t}: no heading {c[key]!r}")

    def test_reads_comment_matches_generated_from(self):
        # fix 5: the first HTML comment is `<!-- Reads: tasks, risks -->` and lists every register the template uses
        for t, f in present():
            with self.subTest(t):
                m = re.search(r"<!--\s*Reads:\s*(.*?)\s*-->", f.read_text(encoding="utf-8"))
                self.assertIsNotNone(m, "missing <!-- Reads: ... --> comment")
                reads = [r.strip() for r in m.group(1).split(",") if r.strip()]
                self.assertEqual(sorted(reads), sorted(CFG["doc_types"][t]["generated_from"]))
                self.assertTrue(set(reads) <= set(CFG["registers"]))

    def test_only_known_placeholders_and_no_leftovers(self):
        for t, f in present():
            with self.subTest(t):
                text = f.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"\{\{\s*(subproject|owner)\s*\}\}")
                self.assertNotRegex(text, r"[؀-ۿ]")  # no Arabic in v0.1
                self.assertNotRegex(text, r"https?://")

    def test_acme_documents_pass_structure_check(self):
        root = Path(tempfile.mkdtemp()) / "acme"
        try:
            shutil.copytree(REPO / "tests/fixtures/acme", root)
            p = subprocess.run([sys.executable, str(SCRIPTS / "structure_check.py"), "--project", str(root)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        finally:
            shutil.rmtree(root.parent)

    def test_no_template_line_is_a_bare_bullet(self):
        for f in sorted(TEMPLATES.glob("*.md")):
            with self.subTest(f.name):
                for lineno, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                    self.assertNotRegex(line, r"^-\s*$", f"{f.name}:{lineno}")

    def test_open_questions_bullet_is_a_placeholder(self):
        for f in sorted(TEMPLATES.glob("*.md")):
            with self.subTest(f.name):
                _, body = pc.split_front_matter(f.read_text(encoding="utf-8"), strict=True)
                oq = [txt for _, title, txt in sc.sections(body) if title == "Open questions"]
                if oq:
                    bullets = [ln.strip() for ln in oq[0].splitlines() if ln.lstrip().startswith("- ")]
                    self.assertTrue(bullets, f"{f.name}: no bullet under Open questions")
                    self.assertEqual(bullets[0], "- {{question}}")

    def test_client_questions_allows_any_topic_sections(self):
        head = '---\ntitle: "Client questions - Acme"\ntype: client-questions\nproject: "Acme"\nmanager: "Sam"\ntemplate_version: 1\nstatus: finished\nlast_updated: "2026-03-15"\n---\n\n# Client questions - Acme\n'
        body = "\n## Hosting\n\n1. Is shared hosting fine?\n\n## Speed\n\n2. Is two seconds fast enough?\n"
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, head + body)[:2]
        self.assertEqual((errors, warns), ([], []))

    def test_benefits_management_plan_structure_and_required_cells(self):
        info = CFG["doc_types"]["benefits-management-plan"]
        self.assertEqual(info["family"], "Initiating")
        self.assertEqual(info["generated_from"], ["benefits", "objectives", "risks", "assumptions"])
        self.assertIs(info["generator"], True)

        good = (
            '---\n'
            'title: "Benefits management plan - Acme Portal"\n'
            'type: benefits-management-plan\n'
            'project: "Acme Portal"\n'
            'manager: "Sam Example"\n'
            'template_version: 1\n'
            'status: finished\n'
            'last_updated: "2026-03-15"\n'
            '---\n\n'
            '# Benefits management plan - Acme Portal\n\n'
            '## Summary\n'
            'Tracks the promised value for Acme Portal.\n\n'
            '## Strategic alignment\n'
            '- `O-001` supports `BEN-001`.\n\n'
            '## Benefits\n'
            '| ID | Benefit | Kind | Metric | Baseline | Target | Owner |\n'
            '|---|---|---|---|---|---|---|\n'
            '| `BEN-001` | Faster reports | time | Minutes per report | 60 | 20 | sam |\n\n'
            '## Measurement and review schedule\n'
            '| Benefit | Review date | Method | Data source |\n'
            '|---|---|---|---|\n'
            '| `BEN-001` | 2026-09-01 | Export timing | Report log |\n\n'
            '## Dependencies and assumptions\n'
            '- `A-001` remains valid.\n\n'
            '## Dis-benefits\n'
            '- not recorded\n\n'
            '## Risks to the benefits\n'
            '- `R-001` could delay adoption.\n\n'
            '## Ownership after handover and reporting\n'
            'not recorded\n\n'
            '## Approval\n'
            '| Name | Role | Date |\n'
            '|---|---|---|\n'
            '| | | |\n\n'
            '## Open questions\n'
            '- None\n'
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, good)[:2]
        self.assertEqual((errors, warns), ([], []))

        missing_cells = good.replace(
            "| `BEN-001` | Faster reports | time | Minutes per report | 60 | 20 | sam |",
            "| `BEN-001` | Faster reports | time |  | 60 | 20 |  |",
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, missing_cells)[:2]
        self.assertEqual(warns, [])
        self.assertTrue(any("Metric empty" in e for e in errors), errors)
        self.assertTrue(any("Owner empty" in e for e in errors), errors)

    def test_statement_of_work_structure_and_required_cells(self):
        info = CFG["doc_types"]["statement-of-work"]
        self.assertEqual(info["family"], "Planning")
        self.assertEqual(info["name"], "{title}.md")
        self.assertEqual(info["generated_from"], ["vendors", "requirements", "milestones", "budget", "goals"])
        self.assertIs(info["generator"], True)
        self.assertEqual(info["entry"], "vendors")

        good = (
            '---\n'
            'title: "Statement of work - Acme Cloud"\n'
            'type: statement-of-work\n'
            'project: "Acme Portal"\n'
            'manager: "Sam Example"\n'
            'template_version: 1\n'
            'status: finished\n'
            'last_updated: "2026-03-15"\n'
            '---\n\n'
            '# Statement of work - Acme Cloud\n\n'
            '## Purpose\n'
            'Defines delivery scope for `VND-001` (`MSA-2026-01`). This statement of work is not a legal contract.\n\n'
            '## Scope in and out\n'
            '- In scope: `GL-001` hosting migration.\n'
            '- Out of scope: end-user training.\n\n'
            '## Deliverables\n'
            '| Deliverable | Acceptance | Approver |\n'
            '|---|---|---|\n'
            '| `GL-001` Portal hosting | Staging and prod pass smoke tests | Sam Example |\n\n'
            '## Schedule\n'
            '| Milestone | Start | Due | Exit criteria |\n'
            '|---|---|---|---|\n'
            '| `M-001` Go-live | 2026-04-01 | 2026-04-30 | All smoke tests pass |\n\n'
            '## Payment\n'
            '- `B-001` linked via `budget.vendor`: not provided.\n\n'
            '## Standards\n'
            '- `REQ-001` uptime target.\n\n'
            '## Roles\n'
            '| Role | Name | Responsibility |\n'
            '|---|---|---|\n'
            '| Project manager | Sam Example | Accepts deliverables |\n\n'
            '## Changes\n'
            'Handled through a change-request document logged in the changes register.\n\n'
            '## Approval\n'
            '| Name | Role | Date |\n'
            '|---|---|---|\n'
            '| | | |\n\n'
            '## Open questions\n'
            '- None\n'
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, good)[:2]
        self.assertEqual((errors, warns), ([], []))

        missing_cells = good.replace(
            "| `GL-001` Portal hosting | Staging and prod pass smoke tests | Sam Example |",
            "| `GL-001` Portal hosting |  |  |",
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, missing_cells)[:2]
        self.assertEqual(warns, [])
        self.assertTrue(any("Acceptance empty" in e for e in errors), errors)
        self.assertTrue(any("Approver empty" in e for e in errors), errors)

    def test_product_description_structure_and_required_cells(self):
        info = CFG["doc_types"]["product-description"]
        self.assertEqual(info["family"], "Planning")
        self.assertEqual(info["name"], "{title}.md")
        self.assertEqual(info["generated_from"], ["goals", "tasks", "requirements", "tests", "roster"])
        self.assertIs(info["generator"], True)
        self.assertEqual(info["entry"], "goals")

        good = (
            '---\n'
            'title: "Product description - Customer Portal"\n'
            'type: product-description\n'
            'project: "Acme Portal"\n'
            'manager: "Sam Example"\n'
            'template_version: 1\n'
            'status: finished\n'
            'last_updated: "2026-03-15"\n'
            '---\n\n'
            '# Product description - Customer Portal\n\n'
            '## Purpose\n'
            'Delivers `GL-001` so customers can view orders.\n\n'
            '## Parts\n'
            '- `T-001` portal login, linked to `REQ-001`.\n\n'
            '## Format\n'
            'not set\n\n'
            '## Quality criteria\n'
            '- All acceptance tests for `GL-001` pass.\n\n'
            '## Tolerance\n'
            'not set\n\n'
            '## Check method\n'
            '- `TST-001` acceptance check.\n\n'
            '## Responsibilities\n'
            '| Producer | Reviewer | Approver |\n'
            '|---|---|---|\n'
            '| Sam Example | not set | Sam Example |\n\n'
            '## Open questions\n'
            '- Format, tolerance and reviewer are not set.\n'
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, good)[:2]
        self.assertEqual((errors, warns), ([], []))

        missing_cells = good.replace(
            "| Sam Example | not set | Sam Example |",
            "|  |  |  |",
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, missing_cells)[:2]
        self.assertEqual(warns, [])
        self.assertTrue(any("Producer empty" in e for e in errors), errors)
        self.assertTrue(any("Reviewer empty" in e for e in errors), errors)
        self.assertTrue(any("Approver empty" in e for e in errors), errors)

    def test_development_approach_structure(self):
        info = CFG["doc_types"]["development-approach"]
        self.assertEqual(info["family"], "Planning")
        self.assertEqual(info["name"], "{title}.md")
        self.assertEqual(info["generated_from"], ["goals", "milestones"])
        self.assertNotIn("generator", info)

        good = (
            '---\n'
            'title: "Development approach - Acme Portal"\n'
            'type: development-approach\n'
            'project: "Acme Portal"\n'
            'manager: "Sam Example"\n'
            'template_version: 1\n'
            'status: finished\n'
            'last_updated: "2026-03-15"\n'
            '---\n\n'
            '# Development approach - Acme Portal\n\n'
            '## Approach and why\n'
            'Hybrid approach: fixed milestones with iterative delivery inside each phase.\n\n'
            '## Phases and what ends each\n'
            '| Phase / Milestone | Due | Exit criteria |\n'
            '|---|---|---|\n'
            '| `M-001` Beta | 2026-04-30 | All core workflows verified |\n\n'
            '## Delivery rhythm\n'
            'not recorded\n\n'
            '## Per-deliverable differences\n'
            '- not recorded\n\n'
            '## Open questions\n'
            '- Delivery rhythm is not recorded.\n'
        )
        errors, warns = sc.check(REPO / "tests/fixtures/acme", CFG, good)[:2]
        self.assertEqual((errors, warns), ([], []))

    def test_ten_management_plans_shared_contract(self):
        plans = (
            "risk-management-plan",
            "scope-management-plan",
            "requirements-management-plan",
            "schedule-management-plan",
            "cost-management-plan",
            "resource-management-plan",
            "communications-management-plan",
            "procurement-management-plan",
            "change-management-plan",
            "configuration-management-plan",
        )
        generated_plans = {
            "risk-management-plan",
            "schedule-management-plan",
            "cost-management-plan",
            "communications-management-plan",
            "change-management-plan",
        }
        prefix = ["Purpose and scope", "Approach", "Roles and responsibilities", "Records used"]
        suffix = ["Thresholds and escalation", "Reporting and review", "Changing this plan", "Approval", "Open questions"]
        for t in plans:
            with self.subTest(t):
                info = CFG["doc_types"][t]
                self.assertEqual(info["family"], "Planning")
                self.assertEqual(info["name"], "{title}.md")
                if t in generated_plans:
                    self.assertTrue(info.get("generator"))
                else:
                    self.assertNotIn("generator", info)

                text = (TEMPLATES / info["template"]).read_text(encoding="utf-8")
                fm, body = pc.split_front_matter(text, strict=True)

                h2 = [title for lv, title, _ in sc.sections(body) if lv == 2]
                self.assertEqual(h2[:4], prefix)
                self.assertEqual(h2[-5:], suffix)
                self.assertGreater(len(h2), len(prefix) + len(suffix))

                checks = fm.get("checks") or []
                self.assertIn(
                    {"kind": "required_cells", "section": "Roles and responsibilities", "columns": ["Role", "Name", "Responsibility"]},
                    checks,
                )

                m = re.search(r"<!--\s*Reads:\s*(.*?)\s*-->", text)
                self.assertIsNotNone(m, f"{t}: missing Reads comment")
                reads = [r.strip() for r in m.group(1).split(",") if r.strip()]
                self.assertEqual(reads, info["generated_from"])

                for path in info.get("quoted_settings") or []:
                    node = CFG
                    for part in path.split("."):
                        self.assertIsInstance(node, dict, f"{t}: {path} not a map before {part}")
                        self.assertIn(part, node, f"{t}: missing config path {path}")
                        node = node[part]

    def test_release_notes_v2_has_corrections_in_en_and_ar(self):
        text = (TEMPLATES / "release-notes.md").read_text(encoding="utf-8")
        fm, body = pc.split_front_matter(text, strict=True)
        self.assertEqual(fm.get("template_version"), 2)
        h2 = [title for lv, title, _ in sc.sections(body) if lv == 2]
        self.assertIn("Corrections", h2)
        self.assertLess(h2.index("Internal"), h2.index("Corrections"))
        self.assertLess(h2.index("Corrections"), h2.index("Docs to update"))
        ar = pc.localize_template(CFG, "release-notes", "ar")
        self.assertIn("## التصحيحات", ar)


if __name__ == "__main__":
    unittest.main()
