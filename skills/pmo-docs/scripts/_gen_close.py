"""Closing and quality document generators (defect-gap-report, lessons-learned, benefits-review)."""
import math

import pmo_common as pc
from _gen_common import Ctx, Filled, generator, id_number


@generator("defect-gap-report")
def generate_defect_gap_report(ctx: Ctx) -> Filled:
    issues = {i.get("id"): i for i in ctx.data.get("issues", [])}
    tests = ctx.data.get("tests", [])
    failed = sorted((t for t in tests if t.get("status") == "failed"), key=lambda t: id_number(t.get("id")))
    notes = []

    defect_rows = []
    for t in failed:
        ref = t.get("issue")
        iss = next((issues[i] for i in (ref if isinstance(ref, list) else [ref]) if isinstance(i, (str, int)) and i in issues), None)
        if not iss:
            notes.append(f"failed test {t.get('id')} has no linked issue")
        defect_rows.append([t.get("id") or "not set", t.get("title") or "not recorded", t.get("requirement") or "not recorded",
                            t.get("issue") or "not set", (iss.get("severity") or "not recorded") if iss else "not set",
                            pc.person(t.get("owner"), ctx.names)])

    issue_closed = pc.statuses(ctx.cfg, "issues", "closed")
    sev = ctx.cfg.get("vocab", {}).get("issue_severity") or []  # least severe first
    open_issues = sorted((i for i in issues.values() if i.get("status") not in issue_closed),
                         key=lambda i: (-(sev.index(i["severity"]) if i.get("severity") in sev else -1), id_number(i.get("id"))))
    issue_rows = [[i.get("id") or "not set", i.get("title") or "not recorded", i.get("severity") or "not recorded",
                   pc.person(i.get("owner"), ctx.names), i.get("status") or "not recorded", str(i.get("raised") or "not recorded")]
                  for i in open_issues]

    req_closed = pc.statuses(ctx.cfg, "requirements", "closed")
    gap_rows = []
    for r in sorted(ctx.data.get("requirements", []), key=lambda r: id_number(r.get("id"))):
        if r.get("status") in req_closed:
            continue
        states = {t.get("status") for t in tests if t.get("requirement") == r.get("id")}
        if "passed" in states:
            continue
        gap = "no test" if not states else "test failed" if "failed" in states else "test not run"
        gap_rows.append([r.get("id") or "not set", r.get("title") or "not recorded", r.get("priority") or "not recorded", gap])

    counts = f"**Failed tests:** {len(failed)} - **Open issues:** {len(issue_rows)} - **Requirements without a passing test:** {len(gap_rows)}"
    return Filled(
        values={},
        sections={
            "Summary": counts + "\n\n{{At most three sentences summarizing quality state, critical defects, and release readiness.}}",
            "Defects": pc.md_table(["ID", "Failed test", "Requirement", "Issue", "Severity", "Owner"], defect_rows).strip(),
            "Open issues": pc.md_table(["ID", "Issue", "Severity", "Owner", "Status", "Raised"], issue_rows).strip(),
            "Gaps": pc.md_table(["Requirement", "Title", "Priority", "Gap"], gap_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("lessons-learned")
def generate_lessons_learned(ctx: Ctx) -> Filled:
    lessons = sorted(ctx.data.get("lessons", []), key=lambda l: id_number(l.get("id")))
    lesson_closed = pc.statuses(ctx.cfg, "lessons", "closed")
    open_lessons = [l for l in lessons if l.get("status") not in lesson_closed]
    closed_count = len(lessons) - len(open_lessons)

    cat_order = ctx.cfg.get("vocab", {}).get("lesson_category") or []
    grouped: dict[str, list[dict]] = {}
    for l in lessons:
        cat = str(l.get("category") or "").strip() or "not recorded"
        grouped.setdefault(cat, []).append(l)

    ordered_cats = [c for c in cat_order if c in grouped]
    ordered_cats += sorted(c for c in grouped if c not in ordered_cats and c != "not recorded")
    if "not recorded" in grouped:
        ordered_cats.append("not recorded")

    reg_dir = ctx.cfg.get("paths", {}).get("registers", "pmo/registers")
    reg_file = ctx.cfg.get("registers", {}).get("lessons", {}).get("file", "lessons.yaml")
    reg_path = f"{reg_dir}/{reg_file}"

    notes = []
    if not lessons:
        lessons_body = f"No lessons recorded in `{reg_path}` yet. Add entries to the lessons register and regenerate."
        notes.append(f"lessons register has no entries; add entries to {reg_path}")
    else:
        cols = ["ID", "Phase", "Summary", "Root cause", "Recommendation", "Owner", "Status"]
        blocks = []
        for cat in ordered_cats:
            rows = [
                [
                    f"`{l.get('id')}`" if l.get("id") else "not set",
                    l.get("phase") or "not recorded",
                    l.get("summary") or "not recorded",
                    l.get("root_cause") or "not recorded",
                    l.get("recommendation") or "not recorded",
                    pc.person(l.get("owner"), ctx.names),
                    l.get("status") or "not recorded",
                ]
                for l in grouped[cat]
            ]
            blocks.append(f"### {pc.inline(cat)}\n\n{pc.md_table(cols, rows).strip()}")
        lessons_body = "\n\n".join(blocks)

    followup_rows = [
        [
            f"`{l.get('id')}`" if l.get("id") else "not set",
            l.get("category") or "not recorded",
            l.get("recommendation") or "not recorded",
            pc.person(l.get("owner"), ctx.names),
        ]
        for l in open_lessons
    ]

    return Filled(
        values={
            "total": str(len(lessons)),
            "open": str(len(open_lessons)),
            "closed": str(closed_count),
            "categories": str(len(ordered_cats)),
        },
        sections={
            "Lessons by category": lessons_body,
            "Follow-ups still open": pc.md_table(["ID", "Category", "Recommendation", "Owner"], followup_rows).strip(),
        },
        slots={},
        notes=notes,
    )


def _number(v):
    try:
        n = float(str(v).replace(",", "").strip())
    except ValueError:
        return None
    return n if math.isfinite(n) else None


DISBENEFIT_STATUS = {
    "planned": "expected",
    "tracking": "tracking",
    "realised": "occurred",
    "missed": "avoided",
    "dropped": "dropped",
}


def _benefit_row(b, status_map=None):
    actual = b.get("actual")
    has_actual = actual not in (None, "")
    target, got = _number(b.get("target")), _number(actual)
    gap = f"{got - target:+g}" if target is not None and got is not None else ("pending" if not has_actual else "not recorded")
    raw_status = b.get("status")
    status = status_map.get(raw_status, raw_status) if (status_map and raw_status) else raw_status
    return [
        f"`{b.get('id')}`" if b.get("id") else "not set",
        b.get("title") or "not recorded",
        b.get("metric") or "not recorded",
        b.get("baseline") if b.get("baseline") not in (None, "") else "not recorded",
        b.get("target") if b.get("target") not in (None, "") else "not recorded",
        actual if has_actual else "pending",
        gap,
        status or "not recorded",
    ]


@generator("benefits-review")
def generate_benefits_review(ctx: Ctx) -> Filled:
    entries = sorted(ctx.data.get("benefits", []), key=lambda b: id_number(b.get("id")))
    benefits = [b for b in entries if b.get("effect") != "disbenefit"]
    disbenefits = [b for b in entries if b.get("effect") == "disbenefit"]
    reg_dir = ctx.cfg.get("paths", {}).get("registers", "pmo/registers")
    reg_file = ctx.cfg.get("registers", {}).get("benefits", {}).get("file", "benefits.yaml")
    reg_path = f"{reg_dir}/{reg_file}"

    def count(items, status):
        return str(sum(1 for b in items if b.get("status") == status))

    benefit_cols = ["ID", "Benefit", "Metric", "Baseline", "Target", "Actual", "Gap", "Status"]
    disbenefit_cols = ["ID", "Dis-benefit", "Metric", "Baseline", "Expected", "Actual", "Gap", "Status"]
    notes = []
    benefit_rows = [_benefit_row(b) for b in benefits]
    disbenefit_rows = [_benefit_row(b, DISBENEFIT_STATUS) for b in disbenefits]

    if not entries:
        notes.append(f"benefits register has no entries; add entries to {reg_path}")
        benefit_table = f"No benefits recorded in `{reg_path}` yet. Add entries to the benefits register and regenerate.\n\n" + pc.md_table(benefit_cols, []).strip()
    else:
        benefit_table = pc.md_table(benefit_cols, benefit_rows).strip()

    disbenefit_table = pc.md_table(disbenefit_cols, disbenefit_rows).strip()

    return Filled(
        values={
            "total": str(len(benefits)),
            "realised": count(benefits, "realised"),
            "tracking": count(benefits, "tracking"),
            "missed": count(benefits, "missed"),
            "pending": str(sum(1 for b in benefits if b.get("actual") in (None, ""))),
            "dis_total": str(len(disbenefits)),
            "dis_occurred": count(disbenefits, "realised"),
            "dis_tracking": count(disbenefits, "tracking"),
            "dis_avoided": count(disbenefits, "missed"),
            "dis_pending": str(sum(1 for b in disbenefits if b.get("actual") in (None, ""))),
        },
        sections={
            "Benefit table": benefit_table,
            "Dis-benefits": disbenefit_table,
        },
        slots={},
        notes=notes,
        optional={"Dis-benefits"},  # added in template_version 2; an older override still generates
    )
