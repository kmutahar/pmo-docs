"""Closing and quality document generators (defect-gap-report, lessons-learned, benefits-review, test-acceptance, functional-requirements, handover-plan, project-closure, retrospective)."""
import datetime
import math

import pmo_common as pc
from _gen_common import Ctx, Filled, _id_cell, _open_entries, format_id_list, generator, id_number, period_tasks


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
        defect_rows.append([
            t.get("id") or ctx.t("not set"),
            t.get("title") or ctx.t("not recorded"),
            t.get("requirement") or ctx.t("not recorded"),
            t.get("issue") or ctx.t("not set"),
            ctx.enum("issue_severity", iss.get("severity"), "not recorded") if iss else ctx.t("not set"),
            ctx.person(t.get("owner")),
        ])

    issue_closed = pc.statuses(ctx.cfg, "issues", "closed")
    sev = ctx.cfg.get("vocab", {}).get("issue_severity") or []  # least severe first
    open_issues = sorted((i for i in issues.values() if i.get("status") not in issue_closed),
                         key=lambda i: (-(sev.index(i["severity"]) if i.get("severity") in sev else -1), id_number(i.get("id"))))
    issue_rows = [[
        i.get("id") or ctx.t("not set"),
        i.get("title") or ctx.t("not recorded"),
        ctx.enum("issue_severity", i.get("severity"), "not recorded"),
        ctx.person(i.get("owner")),
        ctx.enum("issue_status", i.get("status"), "not recorded"),
        str(i.get("raised")) if i.get("raised") else ctx.t("not recorded"),
    ] for i in open_issues]

    req_closed = pc.statuses(ctx.cfg, "requirements", "closed")
    gap_rows = []
    for r in sorted(ctx.data.get("requirements", []), key=lambda r: id_number(r.get("id"))):
        if r.get("status") in req_closed:
            continue
        states = {t.get("status") for t in tests if t.get("requirement") == r.get("id")}
        if "passed" in states:
            continue
        gap = ctx.t("no test") if not states else ctx.t("test failed") if "failed" in states else ctx.t("test not run")
        gap_rows.append([
            r.get("id") or ctx.t("not set"),
            r.get("title") or ctx.t("not recorded"),
            ctx.enum("priority_order", r.get("priority"), "not recorded"),
            gap,
        ])

    counts = ctx.t(
        "**Failed tests:** {failed} - **Open issues:** {issues} - **Requirements without a passing test:** {gaps}",
        failed=ctx.num(len(failed)),
        issues=ctx.num(len(issue_rows)),
        gaps=ctx.num(len(gap_rows)),
    )
    return Filled(
        values={},
        sections={
            "Summary": counts + "\n\n{{At most three sentences summarizing quality state, critical defects, and release readiness.}}",
            "Defects": ctx.md_table(["ID", "Failed test", "Requirement", "Issue", "Severity", "Owner"], defect_rows).strip(),
            "Open issues": ctx.md_table(["ID", "Issue", "Severity", "Owner", "Status", "Raised"], issue_rows).strip(),
            "Gaps": ctx.md_table(["Requirement", "Title", "Priority", "Gap"], gap_rows).strip(),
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
        lessons_body = ctx.t("No lessons recorded in `{path}` yet. Add entries to the lessons register and regenerate.", path=reg_path)
        notes.append(f"lessons register has no entries; add entries to {reg_path}")
    else:
        cols = ["ID", "Phase", "Summary", "Root cause", "Recommendation", "Owner", "Status"]
        blocks = []
        for cat in ordered_cats:
            cat_label = ctx.t("not recorded") if cat == "not recorded" else ctx.enum("lesson_category", cat)
            rows = [
                [
                    f"`{l.get('id')}`" if l.get("id") else ctx.t("not set"),
                    l.get("phase") or ctx.t("not recorded"),
                    l.get("summary") or ctx.t("not recorded"),
                    l.get("root_cause") or ctx.t("not recorded"),
                    l.get("recommendation") or ctx.t("not recorded"),
                    ctx.person(l.get("owner")),
                    ctx.enum("lesson_status", l.get("status"), "not recorded"),
                ]
                for l in grouped[cat]
            ]
            blocks.append(f"### {pc.inline(cat_label)}\n\n{ctx.md_table(cols, rows).strip()}")
        lessons_body = "\n\n".join(blocks)

    followup_rows = [
        [
            f"`{l.get('id')}`" if l.get("id") else ctx.t("not set"),
            ctx.enum("lesson_category", l.get("category"), "not recorded"),
            l.get("recommendation") or ctx.t("not recorded"),
            ctx.person(l.get("owner")),
        ]
        for l in open_lessons
    ]

    return Filled(
        values={
            "total": ctx.num(len(lessons)),
            "open": ctx.num(len(open_lessons)),
            "closed": ctx.num(closed_count),
            "categories": ctx.num(len(ordered_cats)),
        },
        sections={
            "Lessons by category": lessons_body,
            "Follow-ups still open": ctx.md_table(["ID", "Category", "Recommendation", "Owner"], followup_rows).strip(),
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


def _benefit_row(b, status_map=None, ctx: Ctx | None = None):
    t = ctx.t if ctx is not None else (lambda s, **kw: s.format(**kw) if kw else s)
    actual = b.get("actual")
    has_actual = actual not in (None, "")
    target, got = _number(b.get("target")), _number(actual)
    if target is not None and got is not None:
        gap = f"{got - target:+g}"
        if ctx is not None and ctx.i18n is not None:
            if ctx.i18n.decimal and ctx.i18n.decimal != ".":
                gap = gap.replace(".", ctx.i18n.decimal)
            gap = ctx.i18n.digits(gap)
    else:
        gap = t("pending") if not has_actual else t("not recorded")
    raw_status = b.get("status")
    if status_map and raw_status:
        mapped = status_map.get(raw_status, raw_status)
        if ctx is not None:
            status = t(mapped) if mapped in ("expected", "occurred", "avoided") else ctx.enum("benefit_status", mapped)
        else:
            status = mapped
    else:
        status = ctx.enum("benefit_status", raw_status, "not recorded") if ctx is not None else (raw_status or "not recorded")
    return [
        f"`{b.get('id')}`" if b.get("id") else t("not set"),
        b.get("title") or t("not recorded"),
        b.get("metric") or t("not recorded"),
        b.get("baseline") if b.get("baseline") not in (None, "") else t("not recorded"),
        b.get("target") if b.get("target") not in (None, "") else t("not recorded"),
        actual if has_actual else t("pending"),
        gap,
        status or t("not recorded"),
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
        return ctx.num(sum(1 for b in items if b.get("status") == status))

    benefit_cols = ["ID", "Benefit", "Metric", "Baseline", "Target", "Actual", "Gap", "Status"]
    disbenefit_cols = ["ID", "Dis-benefit", "Metric", "Baseline", "Expected", "Actual", "Gap", "Status"]
    notes = []
    benefit_rows = [_benefit_row(b, ctx=ctx) for b in benefits]
    disbenefit_rows = [_benefit_row(b, DISBENEFIT_STATUS, ctx=ctx) for b in disbenefits]

    if not entries:
        notes.append(f"benefits register has no entries; add entries to {reg_path}")
        benefit_table = ctx.t("No benefits recorded in `{path}` yet. Add entries to the benefits register and regenerate.", path=reg_path) + "\n\n" + ctx.md_table(benefit_cols, []).strip()
    else:
        benefit_table = ctx.md_table(benefit_cols, benefit_rows).strip()

    disbenefit_table = ctx.md_table(disbenefit_cols, disbenefit_rows).strip()

    return Filled(
        values={
            "total": ctx.num(len(benefits)),
            "realised": count(benefits, "realised"),
            "tracking": count(benefits, "tracking"),
            "missed": count(benefits, "missed"),
            "pending": ctx.num(sum(1 for b in benefits if b.get("actual") in (None, ""))),
            "dis_total": ctx.num(len(disbenefits)),
            "dis_occurred": count(disbenefits, "realised"),
            "dis_tracking": count(disbenefits, "tracking"),
            "dis_avoided": count(disbenefits, "missed"),
            "dis_pending": ctx.num(sum(1 for b in disbenefits if b.get("actual") in (None, ""))),
        },
        sections={
            "Benefit table": benefit_table,
            "Dis-benefits": disbenefit_table,
        },
        slots={},
        notes=notes,
        optional={"Dis-benefits"},  # added in template_version 2; an older override still generates
    )


@generator("test-acceptance")
def generate_test_acceptance(ctx: Ctx) -> Filled:
    envs = sorted(
        (e for e in ctx.data.get("environments", []) if e.get("kind") in ("test", "staging")),
        key=lambda e: id_number(e.get("id")),
    )
    env_rows = [
        [
            _id_cell(e, ctx),
            e.get("name") or ctx.t("not recorded"),
            e.get("location") or ctx.t("not recorded"),
            e.get("branch") or ctx.t("not recorded"),
        ]
        for e in envs
    ]

    tests = sorted(ctx.data.get("tests", []), key=lambda t: id_number(t.get("id")))
    test_rows = []
    counts = {"passed": 0, "failed": 0, "blocked": 0, "skipped": 0}
    tests_by_req: dict[str, list[dict]] = {}
    for tst in tests:
        st = tst.get("status")
        if st in counts:
            counts[st] += 1
        req = tst.get("requirement")
        if req:
            for rid in (req if isinstance(req, list) else [req]):
                if rid:
                    tests_by_req.setdefault(str(rid), []).append(tst)
        req_cell = format_id_list(req, ctx.i18n) if req else ctx.t("not recorded")
        test_rows.append([
            _id_cell(tst, ctx),
            tst.get("title") or ctx.t("not recorded"),
            ctx.enum("test_kind", tst.get("kind"), "not recorded"),
            ctx.enum("priority_order", tst.get("priority"), "not recorded"),
            req_cell,
            tst.get("expected") or ctx.t("not recorded"),
            ctx.enum("test_status", st, "not recorded"),
            str(tst.get("run_on")) if tst.get("run_on") else ctx.t("not recorded"),
        ])

    results_tpl = ctx.t("**Results:** {{passed}} passed, {{failed}} failed, {{blocked}} blocked, {{not_run}} not run. {{skipped}} skipped.")
    results_body = (
        results_tpl
        .replace("{{passed}}", ctx.num(counts["passed"]))
        .replace("{{failed}}", ctx.num(counts["failed"]))
        .replace("{{blocked}}", ctx.num(counts["blocked"]))
        .replace("{{not_run}}", ctx.num(len(tests) - sum(counts.values())))  # planned or no status
        .replace("{{skipped}}", ctx.num(counts["skipped"]))
    )

    notes = []
    cov_rows = []
    uncovered = []
    for r in sorted(ctx.data.get("requirements", []), key=lambda x: id_number(x.get("id"))):
        rid = r.get("id")
        linked = tests_by_req.get(str(rid), []) if rid else []
        statuses = {t.get("status") for t in linked}
        if not linked:
            cov = ctx.t("not covered")
            if rid:
                uncovered.append(str(rid))
        elif "failed" in statuses:
            cov = ctx.t("failing")
        elif "passed" in statuses:
            cov = ctx.t("covered")
        else:
            cov = ctx.t("not covered")
            if rid:
                uncovered.append(str(rid))
        cov_rows.append([
            _id_cell(r, ctx),
            r.get("title") or ctx.t("not recorded"),
            format_id_list([t.get("id") for t in linked], ctx.i18n),
            cov,
        ])
    if uncovered:
        notes.append(f"{len(uncovered)} requirements are not covered by a passing test: {', '.join(uncovered)}")

    return Filled(
        values={},
        sections={
            "Test environment": ctx.md_table(["ID", "Environment", "Location", "Branch"], env_rows).strip(),
            "Test cases": ctx.md_table(["ID", "Test", "Kind", "Priority", "Requirement", "Expected", "Status", "Run on"], test_rows).strip(),
            "Results": results_body,
            "Requirements coverage": ctx.md_table(["Requirement", "Title", "Tests", "Status"], cov_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("functional-requirements")
def generate_functional_requirements(ctx: Ctx) -> Filled:
    prio_list = ctx.cfg.get("vocab", {}).get("priority_order") or []

    def req_key(r):
        p = r.get("priority")
        return (p not in prio_list, prio_list.index(p) if p in prio_list else 0, str(p or ""), id_number(r.get("id")))

    all_reqs = ctx.data.get("requirements", [])
    func_reqs = sorted((r for r in all_reqs if r.get("kind") == "functional"), key=req_key)
    nonfunc_reqs = sorted((r for r in all_reqs if r.get("kind") in ("quality", "constraint")), key=req_key)

    sum_rows = []
    req_blocks = []
    for r in func_reqs:
        rid = r.get("id") or ctx.t("not set")
        title = r.get("title") or ctx.t("not recorded")
        prio = ctx.enum("priority_order", r.get("priority"), "not recorded")
        status = ctx.enum("requirement_status", r.get("status"), "not recorded")
        sum_rows.append([_id_cell(r, ctx), title, prio, status])

        owner = ctx.person(r.get("owner"))
        desc = r.get("description") or ctx.t("not recorded")
        acc = r.get("acceptance") or ctx.t("not recorded")
        src = ctx.person(r.get("source")) if r.get("source") in ctx.names else (r.get("source") or ctx.t("not recorded"))
        tasks_str = format_id_list(r.get("related_tasks"), ctx.i18n)
        req_blocks.append(
            f"### {rid} - {pc.inline(title)}\n"
            + ctx.t("- **Priority:** {priority} - **Status:** {status} - **Owner:** {owner}",
                    priority=pc.inline(prio), status=pc.inline(status), owner=pc.inline(owner)) + "\n"
            + ctx.t("- **Description:** {description}", description=pc.inline(desc)) + "\n"
            + ctx.t("- **Acceptance criteria:** {acceptance}", acceptance=pc.inline(acc)) + "\n"
            + ctx.t("- **Source:** {source}", source=pc.inline(src)) + "\n"
            + ctx.t("- **Linked tasks:** {tasks}", tasks=tasks_str)
        )

    nf_rows = [
        [
            _id_cell(r, ctx),
            r.get("title") or ctx.t("not recorded"),
            ctx.enum("requirement_kind", r.get("kind"), "not recorded"),
            r.get("acceptance") or ctx.t("not recorded"),
            ctx.enum("requirement_status", r.get("status"), "not recorded"),
        ]
        for r in nonfunc_reqs
    ]

    return Filled(
        values={},
        sections={
            "Summary": ctx.md_table(["ID", "Requirement", "Priority", "Status"], sum_rows).strip(),
            "Requirements": "\n\n".join(req_blocks) if req_blocks else f"- {ctx.t('None')}",
            "Quality and constraints": ctx.md_table(["ID", "Requirement", "Kind", "Acceptance", "Status"], nf_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("handover-plan")
def generate_handover_plan(ctx: Ctx) -> Filled:
    goal_done = set(pc.statuses(ctx.cfg, "goals", "done") or pc.statuses(ctx.cfg, "tasks", "done"))
    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    custody_rows = []
    for g in sorted(ctx.data.get("goals", []), key=lambda x: id_number(x.get("id"))):
        if g.get("accepted_on") or g.get("status") in goal_done:
            gid = g.get("id")
            title = pc.inline(g.get("title") or ctx.t("not recorded"))
            custody_rows.append([f"`{gid}` {title}" if gid else title, "{{custodian}}", "{{location}}", ctx.t("no")])
    for t in sorted(ctx.data.get("tasks", []), key=lambda x: id_number(x.get("id"))):
        if t.get("status") in task_done:
            tid = t.get("id")
            title = pc.inline(t.get("title") or ctx.t("not recorded"))
            custody_rows.append([f"`{tid}` {title}" if tid else title, "{{custodian}}", "{{location}}", ctx.t("no")])

    roster_roles = {r.get("slug"): r.get("role") for r in ctx.data.get("roster", []) if isinstance(r, dict) and r.get("slug")}
    env_rows = []
    for e in sorted(ctx.data.get("environments", []), key=lambda x: id_number(x.get("id"))):
        eid = e.get("id")
        ename = pc.inline(e.get("name") or ctx.t("not recorded"))
        owner = e.get("owner")
        role = roster_roles.get(owner) if isinstance(owner, str) else None
        cur_role = role or ctx.person(owner)
        env_rows.append([f"`{eid}` {ename}" if eid else ename, cur_role, "{{new}}", "{{transferred}}"])

    return Filled(
        values={},
        sections={
            "Deliverables custody": ctx.md_table(["Deliverable", "Custodian team", "Location", "Accepted"], custody_rows).strip(),
            "Environment and access ownership": ctx.md_table(["Environment", "Current owner role", "New owner role", "Access transferred"], env_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("project-closure")
def generate_project_closure(ctx: Ctx) -> Filled:
    notes = []

    # 1. Objectives and goals
    obj_closed = set(pc.statuses(ctx.cfg, "objectives", "closed"))
    og_rows = []
    for o in sorted(ctx.data.get("objectives", []), key=lambda x: id_number(x.get("id"))):
        measure = o.get("measure")
        target = o.get("target")
        if measure and target not in (None, ""):
            tgt = f"{measure}: {target}"
        elif measure:
            tgt = str(measure)
        elif target not in (None, ""):
            tgt = str(target)
        else:
            tgt = ctx.t("not recorded")
        res = ctx.t("met") if o.get("status") in obj_closed else ctx.t("not verified")
        og_rows.append([_id_cell(o, ctx), ctx.t("objective"), tgt, res, ctx.t("none yet")])
    for g in sorted(ctx.data.get("goals", []), key=lambda x: id_number(x.get("id"))):
        acc_on = g.get("accepted_on")
        res = ctx.t("met") if acc_on else ctx.t("not verified")
        ev = str(acc_on) if acc_on else ctx.t("none yet")
        og_rows.append([_id_cell(g, ctx), ctx.t("goal"), g.get("acceptance") or ctx.t("not set"), res, ev])

    # 2. Schedule
    sched_rows = []
    for m in sorted(ctx.data.get("milestones", []), key=lambda x: id_number(x.get("id"))):
        mid = m.get("id")
        title = pc.inline(m.get("title") or ctx.t("not recorded"))
        sched_rows.append([
            f"`{mid}` {title}" if mid else title,
            str(m.get("due")) if m.get("due") else ctx.t("not set"),
            ctx.t("not recorded"),
            ctx.t("not recorded"),
        ])

    # 3. Budget
    proj_cur = (ctx.cfg.get("project") or {}).get("currency") or ""
    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    budget_rows = []
    for b in sorted(ctx.data.get("budget", []), key=lambda x: id_number(x.get("id"))):
        if b.get("status") in budget_closed:
            continue
        bid = b.get("id")
        item = pc.inline(b.get("item") or ctx.t("not recorded"))
        cur = b.get("currency") or proj_cur
        cur_sfx = f" {cur}" if cur else ""
        low, high, med = b.get("low"), b.get("high"), b.get("medium")
        if pc.is_number(low) and pc.is_number(high):
            est = f"{ctx.fmt_amount(low)} - {ctx.fmt_amount(high)}{cur_sfx}"
        elif pc.is_number(med):
            est = f"{ctx.fmt_amount(med)}{cur_sfx}"
        else:
            est = ctx.t("not recorded")
        act = b.get("actual")
        appr = b.get("approved")
        if pc.is_number(act):
            final_str = f"{ctx.fmt_amount(act)}{cur_sfx}"
            if pc.is_number(appr):
                diff = act - appr
                sign = "+" if diff > 0 else ""
                var_str = f"{sign}{ctx.fmt_amount(diff)}{cur_sfx}"
            else:
                var_str = ctx.t("not recorded")
        else:
            final_str = ctx.t("not recorded")
            var_str = ctx.t("not recorded")
        budget_rows.append([f"`{bid}` {item}" if bid else item, est, final_str, var_str])

    # 4. Changes (approved/implemented only)
    chg_accepted = set(pc.statuses(ctx.cfg, "changes", "accepted"))
    chg_rows = []
    for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id"))):
        if c.get("status") in chg_accepted:
            chg_rows.append([
                _id_cell(c, ctx),
                c.get("title") or ctx.t("not recorded"),
                ctx.enum("change_status", c.get("status"), "not recorded"),
                str(c.get("decided_on") or c.get("date") or ctx.t("not set")),
            ])

    # 5. Dropped or deferred
    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    task_closed = set(pc.statuses(ctx.cfg, "tasks", "closed"))
    task_dropped = task_closed - task_done
    dd_rows = []
    for t in sorted(ctx.data.get("tasks", []), key=lambda x: id_number(x.get("id"))):
        st = t.get("status")
        if st in task_dropped:
            disp = ctx.t("dropped")
        elif st not in task_closed:
            disp = ctx.t("deferred")
        else:
            continue
        tid = t.get("id")
        title = pc.inline(t.get("title") or ctx.t("not recorded"))
        dd_rows.append([f"`{tid}` {title}" if tid else title, ctx.t("not recorded"), disp])
    req_closed = set(pc.statuses(ctx.cfg, "requirements", "closed"))
    for r in sorted(ctx.data.get("requirements", []), key=lambda x: id_number(x.get("id"))):
        st = r.get("status")
        if st == "dropped":
            disp = ctx.t("dropped")
        elif st not in req_closed and st != "implemented":  # built, awaiting verification
            disp = ctx.t("deferred")
        else:
            continue
        rid = r.get("id")
        title = pc.inline(r.get("title") or ctx.t("not recorded"))
        dd_rows.append([f"`{rid}` {title}" if rid else title, ctx.t("not recorded"), disp])

    # 6. Residual risks and issues
    res_rows = []
    unassigned_res = []
    for reg, vocab_key in (("risks", "risk_status"), ("issues", "issue_status")):
        for e in _open_entries(ctx, reg):
            ht = e.get("handed_to")
            if not ht and e.get("id"):
                unassigned_res.append(str(e.get("id")))
            res_rows.append([
                _id_cell(e, ctx),
                e.get("title") or ctx.t("not recorded"),
                ctx.enum(vocab_key, e.get("status"), "not recorded"),
                ht or ctx.t("not assigned"),
            ])
    if unassigned_res:
        notes.append(f"{len(unassigned_res)} residual risks or issues have no handed_to: {', '.join(unassigned_res)}")

    # 7. Team and environments (roster, environments, schedule)
    te_rows = []
    for r in ctx.data.get("roster", []):
        name = r.get("name") or r.get("slug") or ctx.t("not set")
        te_rows.append([name, ctx.t("not recorded"), ctx.t("not recorded")])
    for e in sorted(ctx.data.get("environments", []), key=lambda x: id_number(x.get("id"))):
        eid = e.get("id")
        ename = pc.inline(e.get("name") or ctx.t("not recorded"))
        te_rows.append([f"`{eid}` {ename}" if eid else ename, ctx.t("not recorded"), ctx.t("not recorded")])
    for s in ctx.cfg.get("schedule") or []:
        if isinstance(s, dict) and s.get("recipe"):
            label = f"{s['recipe']} ({s['when']})" if s.get("when") else str(s["recipe"])
            te_rows.append([label, ctx.t("not recorded"), ctx.t("not recorded")])

    return Filled(
        values={},
        sections={
            "Objectives and goals": ctx.md_table(["ID", "Kind", "Target or acceptance", "Result", "Evidence"], og_rows).strip(),
            "Schedule": ctx.md_table(["Milestone", "Planned", "Final", "Variance (days)"], sched_rows).strip(),
            "Budget": ctx.md_table(["Item", "Estimate", "Final spend", "Variance"], budget_rows).strip(),
            "Changes": ctx.md_table(["CR", "Change", "Decision", "Date"], chg_rows).strip(),
            "Dropped or deferred": ctx.md_table(["Item", "Reason", "Disposition"], dd_rows).strip(),
            "Residual risks and issues": ctx.md_table(["ID", "Risk or issue", "Status", "Handed to"], res_rows).strip(),
            "Team and environments": ctx.md_table(["Person, environment or scheduled run", "Released, retired, kept, stopped or paused", "Date"], te_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("retrospective")
def generate_retrospective(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    months = None
    if (w_end - w_start).days > 7:  # a week keeps its one month; a longer window takes every month it touches
        months = {(w_start + datetime.timedelta(days=n)).strftime("%Y-%m") for n in range((w_end - w_start).days + 1)}
    tasks, notes = period_tasks(ctx, months)
    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    task_dropped = set(pc.statuses(ctx.cfg, "tasks", "closed")) - task_done
    tasks = [t for t in tasks if t.get("status") not in task_dropped]
    delivered = sum(1 for t in tasks if t.get("status") in task_done)

    chgs = []
    for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id"))):
        cd = pc.to_date(c.get("decided_on") or c.get("date"))
        if cd is not None and w_start <= cd <= w_end:
            chgs.append(c)

    iss = []
    for i in sorted(ctx.data.get("issues", []), key=lambda x: id_number(x.get("id"))):
        rd = pc.to_date(i.get("raised"))
        resd = pc.to_date(i.get("resolved"))
        if (rd is not None and w_start <= rd <= w_end) or (resd is not None and w_start <= resd <= w_end):
            iss.append(i)

    chg_ids = f" ({format_id_list([c.get('id') for c in chgs], ctx.i18n)})" if chgs else ""
    iss_ids = f" ({format_id_list([i.get('id') for i in iss], ctx.i18n)})" if iss else ""
    facts_lines = [
        ctx.t("- Planned vs delivered: {delivered} of {planned} tasks", delivered=ctx.num(delivered), planned=ctx.num(len(tasks))),
        ctx.t("- Changes during the period: {count}", count=ctx.num(len(chgs))) + chg_ids,
        ctx.t("- Issues and incidents: {count}", count=ctx.num(len(iss))) + iss_ids,
    ]

    return Filled(
        values={},
        sections={
            "Facts": "\n".join(facts_lines),
        },
        slots={},
        notes=notes,
    )
