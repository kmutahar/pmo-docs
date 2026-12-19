"""Budget currency and project exchange rates (render_views.py) on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_budget_currency"""
import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts"))
import render_views as rv  # noqa: E402


class BudgetCurrency(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def edit(self, path, old, new):
        f = self.root / path
        text = f.read_text(encoding="utf-8")
        self.assertIn(old, text)
        f.write_text(text.replace(old, new), encoding="utf-8")

    def run_rv(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = rv.main(["--project", str(self.root), *extra])
        return code, out.getvalue()

    def test_acme_renders_clean_and_shows_the_column(self):
        self.assertEqual(self.run_rv("--check")[0], 0)
        view = (self.root / "pmo/views/budget.md").read_text(encoding="utf-8")
        self.assertIn("| currency |", view)
        self.assertIn("| EUR |", view)

    def test_missing_rate_says_what_to_add(self):
        self.edit("pmo/config.yaml", "  exchange_rates: { EUR: 1.08 }\n", "")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-003: currency EUR has no rate. Add project.exchange_rates.EUR "
                      "(project currency units per 1 EUR) to pmo/config.yaml", out)

    def test_row_currency_without_project_currency(self):
        self.edit("pmo/config.yaml", "  currency: USD\n", "")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-003: currency EUR needs a project currency. Set project.currency", out)

    def test_row_with_no_currency_never_errors_without_project_currency(self):
        self.edit("pmo/config.yaml", "  currency: USD\n  exchange_rates: { EUR: 1.08 }\n", "")
        self.edit("pmo/registers/budget.yaml", "currency: EUR, ", "")
        self.assertEqual(self.run_rv()[0], 0)

    def test_bad_codes(self):
        self.edit("pmo/config.yaml", "currency: USD", "currency: usd")
        self.edit("pmo/config.yaml", "{ EUR: 1.08 }", "{ eur: 1.08 }")
        code, out = self.run_rv()
        self.assertEqual(code, 2)
        self.assertIn("project.currency `usd` must be 3 uppercase letters", out)
        self.assertIn("project.exchange_rates key `eur` must be 3 uppercase letters", out)

    def test_bad_rates(self):
        for rate in ("0", "-1", "abc", "true"):
            with self.subTest(rate=rate):
                self.edit("pmo/config.yaml", "EUR: 1.08", f"EUR: {rate}")
                code, out = self.run_rv()
                self.assertEqual(code, 2)
                self.assertIn("project.exchange_rates.EUR", out)
                self.assertIn("must be a positive number", out)
                self.edit("pmo/config.yaml", f"EUR: {rate}", "EUR: 1.08")

    def test_rate_for_the_project_currency(self):
        self.edit("pmo/config.yaml", "{ EUR: 1.08 }", "{ EUR: 1.08, USD: 1 }")
        code, out = self.run_rv()
        self.assertEqual(code, 2)
        self.assertIn("project.exchange_rates.USD is not needed", out)

    def test_bad_row_currency(self):
        self.edit("pmo/registers/budget.yaml", "currency: EUR", "currency: euro")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-003: currency 'euro' must be 3 uppercase letters", out)

    def view(self):
        self.assertEqual(self.run_rv()[0], 0)
        return (self.root / "pmo/views/budget.md").read_text(encoding="utf-8")

    def append(self, line):
        f = self.root / "pmo/registers/budget.yaml"
        f.write_text(f.read_text(encoding="utf-8") + f"  - {line}\n", encoding="utf-8")

    def test_number_fields_reject_text_and_bool(self):
        for bad in ("TBD", "true"):
            for field in ("low", "approved", "rate"):
                with self.subTest(field=field, bad=bad):
                    self.append("{id: B-009, item: X, currency: EUR, %s: %s}" % (field, bad))
                    code, out = self.run_rv()
                    self.assertEqual(code, 1)
                    self.assertIn(f"budget B-009: {field} ", out)
                    self.assertIn("must be a number", out)
                    f = self.root / "pmo/registers/budget.yaml"
                    f.write_text(f.read_text(encoding="utf-8").rsplit("  - {id: B-009", 1)[0], encoding="utf-8")

    def test_vendors_value_is_checked_through_numbers(self):
        (self.root / "pmo/registers/vendors.yaml").write_text(
            "vendors:\n  - {id: VND-001, vendor: X, item: Y, value: lots, status: active}\n", encoding="utf-8")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("vendors VND-001: value 'lots' must be a number", out)

    def test_unknown_category_and_status(self):
        self.append("{id: B-009, item: X, category: gold, status: maybe}")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-009: category 'gold' not in", out)
        self.assertIn("budget B-009: status 'maybe' not in", out)

    def test_row_without_status_is_valid_and_planned(self):
        self.assertEqual(self.run_rv("--check")[0], 0)
        self.append("{id: B-009, item: X, status: cancelled}")
        self.assertEqual(self.run_rv()[0], 0)

    def test_bad_period(self):
        self.append("{id: B-009, item: X, period: 2026-13}")
        self.assertIn("budget B-009: period '2026-13' is not a YYYY-MM month", self.run_rv()[1])

    def test_vendor_ref(self):
        (self.root / "pmo/registers/vendors.yaml").write_text(
            "vendors:\n  - {id: VND-001, vendor: X, item: Y, status: active}\n", encoding="utf-8")
        self.append("{id: B-008, item: X, vendor: VND-001}")
        self.assertEqual(self.run_rv()[0], 0)
        self.append("{id: B-009, item: X, vendor: VND-099}")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-009: vendor 'VND-099' is not an id in vendors", out)

    def test_row_rate_replaces_the_exchange_rate(self):
        self.edit("pmo/config.yaml", "  exchange_rates: { EUR: 1.08 }\n", "")
        self.edit("pmo/registers/budget.yaml", "currency: EUR,", "currency: EUR, rate: 2,")
        self.assertEqual(self.run_rv()[0], 0)

    def test_rate_not_needed_or_not_positive(self):
        self.append("{id: B-007, item: X, rate: 2}")
        self.append("{id: B-008, item: X, currency: USD, rate: 2}")
        self.append("{id: B-009, item: X, currency: EUR, rate: 0}")
        code, out = self.run_rv()
        self.assertEqual(code, 1)
        self.assertIn("budget B-007: rate is not needed", out)
        self.assertIn("budget B-008: rate is not needed", out)
        self.assertIn("budget B-009: rate 0 must be a positive number", out)

    def test_unused_cost_columns_are_hidden(self):
        # Acme with no cost field in any row shows the old columns, plus the Total row
        f = self.root / "pmo/registers/budget.yaml"
        f.write_text("budget:\n  - {id: B-001, item: Hosting, low: 100, medium: 150, high: 250, origin: stated}\n", encoding="utf-8")
        head = self.view().splitlines()[4]
        self.assertEqual(head, "| id | item | low | medium | high | currency | note | origin |")

    def test_used_cost_columns_are_shown(self):
        head = self.view().splitlines()[4]
        for col in ("category", "approved", "actual", "period"):
            self.assertIn(f"| {col} ", head)
        for col in ("committed", "rate", "vendor", "status"):
            self.assertNotIn(f"| {col} ", head)

    def test_total_row_converts_and_skips_cancelled_and_missing(self):
        # B-001 120 actual, B-003 30 EUR at 1.08 = 32.4; cancelled and rated rows
        self.append("{id: B-004, item: X, low: 10, actual: 100, status: cancelled}")
        self.append("{id: B-005, item: X, low: 10, medium: 5, currency: EUR, rate: 2, approved: 7.5}")
        last = self.view().splitlines()[-1]
        cells = [c.strip() for c in last.strip("|").split("|")]
        head = [c.strip() for c in self.view().splitlines()[4].strip("|").split("|")]
        row = dict(zip(head, cells))
        self.assertEqual(row["id"], "Total (USD)")
        self.assertEqual(row["low"], "141.6")        # 100 + 0 + 20*1.08 + 10*2; B-004 left out
        self.assertEqual(row["medium"], "242.4")     # 150 + 50 + 30*1.08 + 5*2; no missing counted as 0
        self.assertEqual(row["approved"], "165")     # 150 + 7.5*2
        self.assertEqual(row["actual"], "152.4")     # 120 + 30*1.08; B-004 cancelled
        self.assertNotIn("committed", row)

    def test_no_total_without_project_currency(self):
        self.edit("pmo/config.yaml", "  currency: USD\n  exchange_rates: { EUR: 1.08 }\n", "")
        self.edit("pmo/registers/budget.yaml", "currency: EUR, ", "")
        self.assertNotIn("Total", self.view())


if __name__ == "__main__":
    unittest.main()
