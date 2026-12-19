"""Tests for the five management-plan generators in scripts/_gen_manage.py on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_gen_manage"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
ACME = REPO / "tests/fixtures/acme"
MANAGE_TYPES = (
    "risk-management-plan",
    "schedule-management-plan",
    "cost-management-plan",
    "communications-management-plan",
    "change-management-plan",
)


def run_script(script, root, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--project", str(root), *args],
        capture_output=True, text=True, encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def set_arabic(root: Path):
    cfg = root / "pmo/config.yaml"
    text = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg.read_text(encoding="utf-8"))
    cfg.write_text(text + "\nlanguages:\n  draft: ar\n", encoding="utf-8")


def fill_agent_blanks(text: str) -> str:
    """Replace remaining {{...}} placeholders with realistic sample text for --check and structure_check tests."""
    text = text.replace("| {{role}} | {{lead}} | {{responsibility}} |", "| Project manager | Sam Example | Owns this plan |")
    return re.sub(r"\{\{[^{}]+\}\}", "not recorded", text)


class ManagementPlanGeneratorsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "acme"
        shutil.copytree(ACME, self.root)

    def test_risk_management_plan_en_and_ar(self):
        code, out, err = run_script("generate.py", self.root, "risk-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`pmo/registers/risks.yaml` ([`../views/risks.md`](../views/risks.md))", out)
        self.assertIn("**Probability and impact levels (`vocab.risk_level`):** low, medium, high", out)
        self.assertIn("**Risk statuses (`vocab.risk_status`):** open, mitigating, closed, occurred", out)

        set_arabic(self.root)
        code, ar, err = run_script("generate.py", self.root, "risk-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## السجلات المستخدمة", ar)
        self.assertIn("**مستويات الاحتمال والأثر (`vocab.risk_level`):** منخفض, متوسط, مرتفع", ar)
        self.assertIn("**حالات المخاطر (`vocab.risk_status`):** مفتوحة, قيد التخفيف, مغلقة, وقعت", ar)

    def test_schedule_management_plan_en_and_ar(self):
        code, out, err = run_script("generate.py", self.root, "schedule-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`pmo/registers/milestones.yaml`", out)
        self.assertIn("`pmo/registers/dependencies.yaml`", out)
        self.assertIn("**Week start (`project.week_start`):** monday", out)
        self.assertIn("**Warning window (`project.rag_amber_milestone_days`):** 7", out)

        set_arabic(self.root)
        code, ar, err = run_script("generate.py", self.root, "schedule-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("## نافذة التنبيه للمعالم", ar)
        self.assertIn("**بداية الأسبوع (`project.week_start`):** monday", ar)
        self.assertIn("**نافذة التنبيه (`project.rag_amber_milestone_days`):** 7", ar)

    def test_cost_management_plan_en_and_ar(self):
        code, out, err = run_script("generate.py", self.root, "cost-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Budget categories (`vocab.budget_category`):** capex, opex, vendor, internal", out)
        self.assertIn("**Project currency (`project.currency`):** USD", out)
        self.assertIn("**Exchange rates (`project.exchange_rates`):**", out)
        self.assertIn("**Amber limit (`project.rag_amber_budget_over_percent`):** 10%", out)

        set_arabic(self.root)
        code, ar, err = run_script("generate.py", self.root, "cost-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**فئات الميزانية (`vocab.budget_category`):** رأسمالي, تشغيلي, مورد, داخلي", ar)
        self.assertIn("**عملة المشروع (`project.currency`):** USD", ar)
        self.assertIn("**حد الحالة الصفراء (`project.rag_amber_budget_over_percent`):** 10%", ar)

    def test_communications_management_plan_reads_stakeholder_channels(self):
        code, out, err = run_script("generate.py", self.root, "communications-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`pmo/registers/stakeholders.yaml`", out)
        self.assertIn("`pmo/registers/roster.yaml`", out)
        self.assertIn("**Week start (`project.week_start`):** monday", out)
        channels = out.split("## Channels")[1].split("## ")[0]
        self.assertNotIn("{{channel}}", channels)
        self.assertIn("- ", channels)

        # Empty stakeholders keeps placeholder for agent
        (self.root / "pmo/registers/stakeholders.yaml").write_text("", encoding="utf-8")
        code, empty_out, err = run_script("generate.py", self.root, "communications-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("- {{channel}}", empty_out.split("## Channels")[1].split("## ")[0])

    def test_change_management_plan_en_and_ar(self):
        code, out, err = run_script("generate.py", self.root, "change-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("`pmo/registers/changes.yaml`", out)
        self.assertIn("**Change statuses (`vocab.change_status`):** proposed, approved, rejected, implemented", out)

        set_arabic(self.root)
        code, ar, err = run_script("generate.py", self.root, "change-management-plan", "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**حالات التغيير (`vocab.change_status`):** مقترح, معتمد, مرفوض, منفّذ", ar)

    def test_filled_drafts_pass_structure_check_and_generate_check(self):
        for lang in ("en", "ar"):
            root = self.tmp / f"acme_{lang}"
            shutil.copytree(ACME, root)
            if lang == "ar":
                set_arabic(root)
            for dt in MANAGE_TYPES:
                with self.subTest(lang=lang, doc_type=dt):
                    code, out, err = run_script("generate.py", root, dt, "--as-of", "2026-03-15")
                    self.assertEqual(code, 0, err)
                    doc_path = Path(out.strip().splitlines()[-1].removeprefix("wrote ").strip())
                    if not doc_path.is_absolute():
                        doc_path = root / doc_path
                    doc_path.write_text(fill_agent_blanks(doc_path.read_text(encoding="utf-8")), encoding="utf-8")

                    sc_code, sc_out, sc_err = run_script("structure_check.py", root, str(doc_path))
                    self.assertEqual(sc_code, 0, sc_out + sc_err)

                    ck_code, ck_out, ck_err = run_script("generate.py", root, "--check", str(doc_path))
                    self.assertEqual(ck_code, 0, ck_out + ck_err)


if __name__ == "__main__":
    unittest.main()
