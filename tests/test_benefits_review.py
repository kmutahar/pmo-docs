"""Tests for the benefits-review document type and generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_benefits_review"""
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/benefits-review.md"
TWO = (
    "benefits:\n"
    "  - {id: BEN-001, title: Faster reports, kind: time, metric: Minutes per report, baseline: '60', target: '20', actual: '25', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
    "  - {id: BEN-002, title: Fewer support calls, kind: cost, metric: Calls per month, baseline: '40', target: '10', owner: sam, review_date: 2026-09-01, status: planned, origin: stated}\n"
)


class BenefitsReview(unittest.TestCase):
    setUp = ll.LessonsLearned.setUp

    def generate(self, text=TWO):
        (self.root / "pmo/registers/benefits.yaml").write_text(text, encoding="utf-8")
        code, out, err = run("generate.py", self.root, "benefits-review", "--as-of", "2026-12-31", "--stdout")
        self.assertEqual(code, 0, err)
        return out, err

    def test_a_benefit_with_no_actual_reads_pending_not_zero(self):
        out, _ = self.generate()
        self.assertIn("**Pending (no actual yet):** 1", out)
        self.assertIn("| `BEN-001` | Faster reports | Minutes per report | 60 | 20 | 25 | +5 | tracking |", out)
        self.assertIn("| `BEN-002` | Fewer support calls | Calls per month | 40 | 10 | pending | pending | planned |", out)

    def test_empty_register_gives_a_note_and_a_message(self):
        out, err = self.generate("benefits: []\n")
        self.assertIn("note: benefits register has no entries", err)
        self.assertIn("No benefits recorded in `pmo/registers/benefits.yaml` yet.", out)

    def test_where_finds_the_type(self):
        code, out, err = run("where.py", self.root, "benefits-review")
        self.assertEqual(code, 0, err)
        self.assertIn("generated_from: benefits", out)

    def test_non_finite_values_do_not_compute_nan_gap(self):
        text = (
            "benefits:\n"
            "  - {id: BEN-001, title: Inf check, kind: time, metric: Score, baseline: '0', target: '10', actual: 'inf', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
            "  - {id: BEN-002, title: NaN check, kind: time, metric: Score, baseline: '0', target: 'nan', actual: '10', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
        )
        out, _ = self.generate(text)
        self.assertIn("| `BEN-001` | Inf check | Score | 0 | 10 | inf | not recorded | tracking |", out)
        self.assertIn("| `BEN-002` | NaN check | Score | 0 | nan | 10 | not recorded | tracking |", out)


if __name__ == "__main__":
    unittest.main()
