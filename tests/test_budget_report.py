"""Tests for the budget-report document type and generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_budget_report"""
import re
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run


def rows(*lines):
    return "budget:\n" + "".join(f"  - {{{x}}}\n" for x in lines)


class BudgetReport(unittest.TestCase):
    setUp = ll.LessonsLearned.setUp

    def generate(self, text=None):
        if text is not None:
            (self.root / "pmo/registers/budget.yaml").write_text(text, encoding="utf-8")
        code, out, err = run("generate.py", self.root, "budget-report", "2026-03", "--stdout")
        self.assertEqual(code, 0, err)
        return out, err

    def rag(self, approved, actual, committed=None):
        extra = f", committed: {committed}" if committed is not None else ""
        out, _ = self.generate(rows(f"id: B-001, item: A, approved: {approved}, actual: {actual}{extra}"))
        return out.split("**RAG:** ", 1)[1].split(" - ", 1)[0]

    def test_acme_variance_and_conversion(self):
        out, _ = self.generate()
        self.assertIn("| B-001 | Hosting | opex | 150 | 150 | 120 |  | 120 | -30 |", out)
        self.assertIn("| B-002 | Payment vendor fee | not set | 50 |  |  |  |  |  |", out)  # no actual: empty, not 0
        self.assertIn("| B-003 | Design licence | not set | 32.4 |  | 32.4 |  | 32.4 |  |", out)  # 30 EUR at 1.08
        self.assertIn("forecast total 152.4 USD vs approved total 150 USD", out)

    def test_committed_only_row_forecasts_the_committed_amount(self):
        out, _ = self.generate(rows("id: B-001, item: A, approved: 100, committed: 40"))
        self.assertIn("| B-001 | A | not set |  | 100 |  | 40 | 40 | -60 |", out)

    def test_cancelled_row_is_left_out(self):
        out, _ = self.generate(rows("id: B-001, item: A, approved: 100, actual: 50", "id: B-002, item: Gone, approved: 900, actual: 900, status: cancelled"))
        self.assertNotIn("Gone", out)
        self.assertIn("approved total 100 USD", out)

    def test_category_and_period_sums_and_empty_sums(self):
        out, _ = self.generate(rows(
            "id: B-001, item: A, category: opex, approved: 100, actual: 30, period: 2026-03",
            "id: B-002, item: B, category: opex, approved: 50, committed: 40, period: 2026-03",
            "id: B-003, item: C, category: capex, low: 5, medium: 7, high: 9, period: 2026-04",
            "id: B-004, item: D",
        ))
        cat = out.split("## Variance by category", 1)[1].split("## Variance by period", 1)[0]
        per = out.split("## Variance by period", 1)[1].split("## Over budget", 1)[0]
        self.assertIn("| opex |  | 150 | 30 | 40 | 70 | -80 |", cat)
        self.assertIn("| capex | 7 |  |  |  |  |  |", cat)  # sums of no values are empty
        self.assertIn("| not set |  |  |  |  |  |  |", cat)
        self.assertIn("| 2026-03 |  | 150 | 30 | 40 | 70 | -80 |", per)
        self.assertIn("| 2026-04 | 7 |  |  |  |  |  |", per)
        self.assertLess(per.index("| 2026-04"), per.index("| not set"))

    def test_group_variance_sums_the_line_variances(self):
        out, _ = self.generate(rows(
            "id: B-001, item: A, category: opex, approved: 100, actual: 30",
            "id: B-002, item: B, category: opex, actual: 40",  # a forecast with no approved has no variance
        ))
        cat = out.split("## Variance by category", 1)[1].split("## Variance by period", 1)[0]
        self.assertIn("| opex |  | 100 | 70 |  | 70 | -70 |", cat)  # not forecast 70 minus approved 100

    def test_over_budget_lists_rows_above_approved(self):
        out, _ = self.generate(rows("id: B-001, item: A, approved: 100, actual: 130", "id: B-002, item: B, approved: 100, actual: 100"))
        over = out.split("## Over budget", 1)[1].split("## Changes", 1)[0]
        self.assertIn("- `B-001` A: forecast 130 vs approved 100 (30 over)", over)
        self.assertNotIn("B-002", over)

    def test_rag_boundaries(self):
        self.assertEqual(self.rag(100, 100), "green")
        self.assertEqual(self.rag(100, 60, 40), "green")
        self.assertEqual(self.rag(100, 110), "amber")  # exactly 10% over
        self.assertEqual(self.rag(100, 111), "red")
        self.assertEqual(self.rag(0, 1), "red")

    def test_rag_over_percent_from_config(self):
        self.assertEqual(self.rag(100, 110), "amber")
        self.assertEqual(self.rag(100, 110.01), "red")

        cfg = self.root / "pmo/config.yaml"
        base = cfg.read_text(encoding="utf-8")

        cfg.write_text(base.replace("project:\n", "project:\n  rag_amber_budget_over_percent: null\n", 1), encoding="utf-8")
        self.assertEqual(self.rag(100, 110), "amber")
        self.assertEqual(self.rag(100, 110.01), "red")

        cfg.write_text(base.replace("project:\n", "project:\n  rag_amber_budget_over_percent: 20\n", 1), encoding="utf-8")
        self.assertEqual(self.rag(100, 120), "amber")
        self.assertEqual(self.rag(100, 120.01), "red")

        cfg.write_text(base.replace("project:\n", "project:\n  rag_amber_budget_over_percent: 0\n", 1), encoding="utf-8")
        self.assertEqual(self.rag(100, 100), "green")
        self.assertEqual(self.rag(100, 100.01), "red")

    def test_no_approved_total_gives_rag_not_set_and_a_note(self):
        out, err = self.generate(rows("id: B-001, item: A, actual: 10"))
        self.assertIn("**RAG:** not set - forecast total 10 USD vs approved total not set\n", out)
        self.assertIn("note: RAG not set: no approved amount", err)

    def test_no_forecast_gives_rag_not_set(self):
        out, err = self.generate(rows("id: B-001, item: A, approved: 10"))
        self.assertIn("**RAG:** not set", out)
        self.assertIn("note: RAG not set: no actual or committed amount", err)

    def test_no_project_currency_sums_plain_numbers_without_a_unit(self):
        cfg = self.root / "pmo/config.yaml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("currency: USD", "currency: null").replace("exchange_rates: { EUR: 1.08 }", "exchange_rates: {}"), encoding="utf-8")
        out, _ = self.generate(rows("id: B-001, item: A, approved: 100, actual: 50"))
        self.assertIn("**RAG:** green - forecast total 50 vs approved total 100\n", out)
        self.assertNotIn("Amounts in", out)

    def test_generated_document_passes_structure_check(self):
        out, _ = self.generate()
        path = self.root / "pmo/documents/2026-03 - Budget report.md"
        path.write_text(out.replace("- {{change}}", "- None"), encoding="utf-8")
        code, so, se = run("structure_check.py", self.root, str(path))
        self.assertEqual(code, 0, so + se)

    def test_template_headings_in_order_and_last_is_open_questions(self):
        text = (REPO / "skills/pmo-docs/assets/templates/budget-report.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M), [
            "Summary", "Budget lines", "Variance by category", "Variance by period", "Over budget", "Changes affecting the budget", "Open questions"])


if __name__ == "__main__":
    unittest.main()
