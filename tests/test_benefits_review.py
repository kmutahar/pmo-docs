"""Tests for the benefits-review document type and generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_benefits_review"""
import re
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/benefits-review.md"
TWO = (
    "benefits:\n"
    "  - {id: BEN-001, title: Faster reports, kind: time, metric: Minutes per report, baseline: '60', target: '20', actual: '25', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
    "  - {id: BEN-002, title: Fewer support calls, kind: cost, metric: Calls per month, baseline: '40', target: '10', owner: sam, review_date: 2026-09-01, status: planned, origin: stated}\n"
)
MIXED = (
    "benefits:\n"
    '  - {id: BEN-001, title: "Faster reports", kind: time, metric: "Minutes", baseline: "60", target: "20", actual: "18", owner: sam, review_date: 2026-09-01, status: realised, origin: stated}\n'
    '  - {id: BEN-002, title: "Fewer calls", effect: benefit, kind: cost, metric: "Calls", baseline: "40", target: "10", actual: "35", owner: sam, review_date: 2026-09-01, status: missed, origin: stated}\n'
    '  - {id: BEN-003, title: "Extra training", effect: disbenefit, kind: time, metric: "Extra hours", baseline: "0", target: "5", actual: "8", owner: sam, review_date: 2026-09-01, status: realised, origin: stated}\n'
    '  - {id: BEN-004, title: "Support spike", effect: disbenefit, kind: cost, metric: "Extra tickets", baseline: "0", target: "10", actual: "0", owner: sam, review_date: 2026-09-01, status: missed, origin: stated}\n'
    '  - {id: BEN-005, title: "Manual retries", effect: disbenefit, kind: quality, metric: "Manual retries", baseline: "0", target: "3", owner: sam, review_date: 2026-09-01, status: planned, origin: stated}\n'
    '  - {id: BEN-006, title: "Audit escalations", effect: disbenefit, kind: risk, metric: "Escalations", baseline: "0", target: "4", actual: "2", owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n'
    '  - {id: BEN-007, title: "Cutover downtime", effect: disbenefit, kind: time, metric: "Downtime", baseline: "0", target: "2", owner: sam, review_date: 2026-09-01, status: dropped, origin: stated}\n'
)


def fill_agent_sections(text):
    """Replace the agent-authored placeholders left by generate.py."""
    return (
        text.replace("{{Summary}}", "Promised value is tracking; recorded dis-benefits are listed below.")
        .replace("{{Adoption and measures}}", "not recorded")
        .replace("- {{variance}}", "- None")
        .replace("| {{action}} | {{lead}} | {{due}} |", "| None |  |  |")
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
        self.assertIn("template_version: 2", out)

    def test_non_finite_values_do_not_compute_nan_gap(self):
        text = (
            "benefits:\n"
            "  - {id: BEN-001, title: Inf check, kind: time, metric: Score, baseline: '0', target: '10', actual: 'inf', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
            "  - {id: BEN-002, title: NaN check, kind: time, metric: Score, baseline: '0', target: 'nan', actual: '10', owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n"
        )
        out, _ = self.generate(text)
        self.assertIn("| `BEN-001` | Inf check | Score | 0 | 10 | inf | not recorded | tracking |", out)
        self.assertIn("| `BEN-002` | NaN check | Score | 0 | nan | 10 | not recorded | tracking |", out)

    def test_effect_field_validates_renders_and_keeps_schema_version_2(self):
        reg = self.root / "pmo/registers/benefits.yaml"
        reg.write_text(
            "benefits:\n"
            '  - {id: BEN-001, title: "Omitted effect", kind: time, owner: sam, status: planned, origin: stated}\n'
            '  - {id: BEN-002, title: "Null effect", effect: null, kind: cost, owner: sam, status: planned, origin: stated}\n'
            '  - {id: BEN-003, title: "Explicit benefit", effect: benefit, kind: revenue, owner: sam, status: realised, origin: stated}\n'
            '  - {id: BEN-004, title: "Explicit disbenefit", effect: disbenefit, kind: quality, owner: sam, status: realised, origin: stated}\n',
            encoding="utf-8",
        )
        code, out, err = run("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        view = (self.root / "pmo/views/benefits.md").read_text(encoding="utf-8")
        self.assertIn("| id | title | effect | kind |", view)
        self.assertIn("| BEN-004 | Explicit disbenefit | disbenefit | quality |", view)

        # register.py can set effect and clear it to null
        code, out, err = run("register.py", self.root, "set", "benefits", "BEN-001", "effect=disbenefit")
        self.assertEqual(code, 0, out + err)
        code, out, err = run("register.py", self.root, "set", "benefits", "BEN-001", "effect=null")
        self.assertEqual(code, 0, out + err)

        # Invalid enum value fails validation
        bad = reg.read_text(encoding="utf-8") + '  - {id: BEN-005, title: "Bad", effect: harm, kind: risk, owner: sam, status: planned}\n'
        reg.write_text(bad, encoding="utf-8")
        code, out, err = run("render_views.py", self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("effect 'harm' not in ['benefit', 'disbenefit']", out + err)

        # List value fails single-value check
        bad_list = reg.read_text(encoding="utf-8").replace("effect: harm", "effect: [benefit]")
        reg.write_text(bad_list, encoding="utf-8")
        code, out, err = run("render_views.py", self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("effect must be one value, not a list", out + err)

        default_cfg = (REPO / "skills/pmo-docs/assets/config.default.yaml").read_text(encoding="utf-8")
        self.assertIn("\nschema_version: 2\n", "\n" + default_cfg)

    def test_disbenefits_shown_apart_with_harm_status_wording(self):
        out, err = self.generate(MIXED)
        self.assertEqual(err.strip(), "")
        self.assertIn("**Benefits:** 2 total - **Realised:** 1 - **Tracking:** 0 - **Missed:** 1 - **Pending (no actual yet):** 0", out)
        self.assertIn("**Dis-benefits:** 5 total - **Occurred:** 1 - **Tracking:** 1 - **Avoided:** 1 - **Pending (no actual yet):** 2", out)

        benefit_sec = out.split("## Benefit table", 1)[1].split("## Dis-benefits", 1)[0]
        dis_sec = out.split("## Dis-benefits", 1)[1].split("## Adoption", 1)[0]

        self.assertIn("| `BEN-001` | Faster reports | Minutes | 60 | 20 | 18 | -2 | realised |", benefit_sec)
        self.assertIn("| `BEN-002` | Fewer calls | Calls | 40 | 10 | 35 | +25 | missed |", benefit_sec)
        for dis_id in ("BEN-003", "BEN-004", "BEN-005", "BEN-006", "BEN-007"):
            self.assertNotIn(dis_id, benefit_sec)

        self.assertIn("| ID | Dis-benefit | Metric | Baseline | Expected | Actual | Gap | Status |", dis_sec)
        self.assertIn("| `BEN-003` | Extra training | Extra hours | 0 | 5 | 8 | +3 | occurred |", dis_sec)
        self.assertIn("| `BEN-004` | Support spike | Extra tickets | 0 | 10 | 0 | -10 | avoided |", dis_sec)
        self.assertIn("| `BEN-005` | Manual retries | Manual retries | 0 | 3 | pending | pending | expected |", dis_sec)
        self.assertIn("| `BEN-006` | Audit escalations | Escalations | 0 | 4 | 2 | -2 | tracking |", dis_sec)
        self.assertIn("| `BEN-007` | Cutover downtime | Downtime | 0 | 2 | pending | pending | dropped |", dis_sec)
        for pos_id in ("BEN-001", "BEN-002"):
            self.assertNotIn(pos_id, dis_sec)
        self.assertNotIn("| realised |", dis_sec)
        self.assertNotIn("| missed |", dis_sec)

    def test_only_disbenefits_keeps_benefit_table_none_without_empty_note(self):
        only_dis = (
            "benefits:\n"
            '  - {id: BEN-001, title: "Extra training", effect: disbenefit, kind: time, metric: "Hours", baseline: "0", target: "2", actual: "4", owner: sam, review_date: 2026-09-01, status: realised, origin: stated}\n'
        )
        out, err = self.generate(only_dis)
        self.assertEqual(err.strip(), "")
        self.assertIn("**Benefits:** 0 total - **Realised:** 0 - **Tracking:** 0 - **Missed:** 0 - **Pending (no actual yet):** 0", out)
        self.assertIn("**Dis-benefits:** 1 total - **Occurred:** 1 - **Tracking:** 0 - **Avoided:** 0 - **Pending (no actual yet):** 0", out)
        benefit_sec = out.split("## Benefit table", 1)[1].split("## Dis-benefits", 1)[0]
        dis_sec = out.split("## Dis-benefits", 1)[1].split("## Adoption", 1)[0]
        self.assertIn("| None |  |  |  |  |  |  |  |", benefit_sec)
        self.assertNotIn("No benefits recorded", benefit_sec)
        self.assertNotIn("BEN-001", benefit_sec)
        self.assertIn("| `BEN-001` | Extra training | Hours | 0 | 2 | 4 | +2 | occurred |", dis_sec)

    def test_generated_draft_passes_structure_check_with_mixed_and_empty_registers(self):
        doc = self.root / "pmo/documents/Benefits review.md"
        for text in (MIXED, "benefits: []\n"):
            out, _ = self.generate(text)
            doc.write_text(fill_agent_sections(out), encoding="utf-8")
            code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
            self.assertEqual(code, 0, chk_out + chk_err)

    def test_v1_template_override_without_disbenefits_still_generates_and_excludes_harm(self):
        tpl_dir = self.root / "pmo/templates"
        tpl_dir.mkdir(parents=True, exist_ok=True)
        orig = TEMPLATE.read_text(encoding="utf-8")
        v1 = orig.replace("template_version: 2", "template_version: 1\nbased_on: benefits-review@1")
        v1 = re.sub(r"\n\*\*Dis-benefits:\*\*[^\n]*\n", "\n", v1)
        v1 = re.sub(r"## Dis-benefits\n.*?(?=## Adoption)", "", v1, flags=re.S)
        (tpl_dir / "benefits-review.md").write_text(v1, encoding="utf-8")

        out, err = self.generate(
            "benefits:\n"
            '  - {id: BEN-001, title: "Faster reports", kind: time, metric: "Minutes", baseline: "60", target: "20", actual: "25", owner: sam, review_date: 2026-09-01, status: tracking, origin: stated}\n'
            '  - {id: BEN-002, title: "Extra training", effect: disbenefit, kind: time, metric: "Hours", baseline: "0", target: "5", actual: "8", owner: sam, review_date: 2026-09-01, status: realised, origin: stated}\n'
        )
        self.assertIn("no `## Dis-benefits` section", err)
        self.assertIn("**Benefits:** 1 total - **Realised:** 0 - **Tracking:** 1 - **Missed:** 0 - **Pending (no actual yet):** 0", out)
        self.assertIn("`BEN-001`", out)
        self.assertNotIn("`BEN-002`", out)


if __name__ == "__main__":
    unittest.main()
