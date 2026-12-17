"""Governance document generators (decision-log, stakeholder-plan, raci-matrix, gate-review, acceptance-certificate, meeting-agenda, meeting-minutes, change-request, client-questions)."""
import pmo_common as pc
from _gen_common import (
    Ctx,
    Filled,
    _budget_totals,
    _end_milestone_label,
    _id_cell,
    _open_entries,
    _risk_issue_tables,
    _window_months,
    format_id_list,
    generator,
    id_number,
)


@generator("decision-log")
def generate_decision_log(ctx: Ctx) -> Filled:
    decisions = sorted(ctx.data.get("decisions", []), key=lambda d: id_number(d.get("id")))
    sum_rows = []
    dec_blocks = []

    for d in decisions:
        did = d.get("id", "")
        dec_id_code = f"`{did}`"
        decision_text = d.get("decision") or d.get("title") or ctx.t("not recorded")
        status = ctx.enum("decision_status", d.get("status"), "not recorded")
        date_str = str(d.get("date")) if d.get("date") else ctx.t("not set")
        decided_by = ctx.person(d.get("decided_by"))
        sum_rows.append([dec_id_code, decision_text, status, date_str, decided_by])

        context = d.get("context") or ctx.t("not recorded")
        opts = d.get("options")
        if isinstance(opts, (list, tuple)):
            opts_str = ", ".join(str(x) for x in opts) if opts else ctx.t("not recorded")
        elif opts:
            opts_str = str(opts)
        else:
            opts_str = ctx.t("not recorded")

        consequences = d.get("consequences") or ctx.t("not recorded")

        sr_items = []
        for k in ("supersedes", "related"):
            val = d.get(k)
            if isinstance(val, (list, tuple)):
                sr_items.extend(str(x) for x in val if x)
            elif val:
                sr_items.append(str(val))
        sr_str = ", ".join(f"`{x}`" for x in sr_items) if sr_items else ctx.t("none")

        title = d.get("title") or ctx.t("not recorded")
        dec_blocks.append(
            f"### {did} - {pc.inline(title)}\n"
            + ctx.t("- **Status:** {status} - **Date:** {date} - **Decided by:** {decided_by}",
                    status=pc.inline(status), date=date_str, decided_by=pc.inline(decided_by)) + "\n"
            + ctx.t("- **Context:** {context}", context=pc.inline(context)) + "\n"
            + ctx.t("- **Decision:** {decision}", decision=pc.inline(decision_text)) + "\n"
            + ctx.t("- **Options considered:** {options}", options=pc.inline(opts_str)) + "\n"
            + ctx.t("- **Consequences:** {consequences}", consequences=pc.inline(consequences)) + "\n"
            + ctx.t("- **Supersedes / related:** {related}", related=pc.inline(sr_str))
        )

    summary_table = ctx.md_table(["ID", "Decision", "Status", "Date", "Decided by"], sum_rows)
    decisions_body = "\n\n".join(dec_blocks)

    return Filled(
        values={},
        sections={
            "Summary": summary_table.strip(),
            "Decisions": decisions_body.strip(),
        },
        slots={},
        notes=[],
    )


@generator("stakeholder-plan")
def generate_stakeholder_plan(ctx: Ctx) -> Filled:
    stakeholders = sorted(ctx.data.get("stakeholders", []), key=lambda s: id_number(s.get("id")))
    closed = set(pc.statuses(ctx.cfg, "stakeholders", "closed"))
    active = [s for s in stakeholders if s.get("status") not in closed]
    inactive_count = len(stakeholders) - len(active)

    levels = ctx.cfg.get("vocab", {}).get("stakeholder_level") or ["low", "medium", "high"]
    top = levels[-1]

    def group_for(s):
        inf = s.get("influence")
        intr = s.get("interest")
        if inf == top and intr == top:
            return 0, ctx.t("Manage closely")
        if inf == top:
            return 1, ctx.t("Keep satisfied")
        if intr == top:
            return 2, ctx.t("Keep informed")
        if inf or intr:
            return 3, ctx.t("Monitor")
        return 4, ctx.t("not set")

    active_sorted = sorted(active, key=lambda s: (group_for(s)[0], id_number(s.get("id"))))
    reg_dir = ctx.cfg.get("paths", {}).get("registers", "pmo/registers")
    reg_file = ctx.cfg.get("registers", {}).get("stakeholders", {}).get("file", "stakeholders.yaml")
    reg_path = f"{reg_dir}/{reg_file}"

    notes = []
    sum_rows = []
    mat_rows = []
    for s in active_sorted:
        sid = f"`{s.get('id')}`" if s.get("id") else ctx.t("not set")
        name = s.get("name") or ctx.t("not recorded")
        owner = ctx.person(s.get("owner"))
        sum_rows.append([
            sid,
            name,
            s.get("org") or ctx.t("not recorded"),
            s.get("role") or ctx.t("not recorded"),
            ctx.enum("stakeholder_level", s.get("influence"), "not set"),
            ctx.enum("stakeholder_level", s.get("interest"), "not set"),
            group_for(s)[1],
            owner,
        ])
        mat_rows.append([
            name,
            "{{message or document}}",
            s.get("channel") or ctx.t("not recorded"),
            s.get("cadence") or ctx.t("not recorded"),
            owner,
        ])

    summary_cols = ["ID", "Stakeholder", "Org", "Role", "Influence", "Interest", "Group", "Owner"]
    matrix_cols = ["Audience", "Message or document", "Channel", "Frequency", "Owner"]
    if not stakeholders:
        notes.append(f"stakeholders register has no entries; add entries to {reg_path}")
    if not active_sorted:
        summary_body = ctx.t("No active stakeholders recorded in `{path}` yet. Add entries to the stakeholders register and regenerate.", path=reg_path) + "\n\n" + ctx.md_table(summary_cols, []).strip()
    else:
        summary_body = ctx.md_table(summary_cols, sum_rows).strip()

    return Filled(
        values={
            "active": ctx.num(len(active_sorted)),
            "total": ctx.num(len(stakeholders)),
            "inactive": ctx.num(inactive_count),
        },
        sections={
            "Stakeholder summary": summary_body,
            "Communication matrix": ctx.md_table(matrix_cols, mat_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("raci-matrix")
def generate_raci_matrix(ctx: Ctx) -> Filled:
    entries = sorted(ctx.data.get("raci", []), key=lambda e: id_number(e.get("id")))
    reg_dir = ctx.cfg.get("paths", {}).get("registers", "pmo/registers")
    reg_file = ctx.cfg.get("registers", {}).get("raci", {}).get("file", "raci.yaml")
    reg_path = f"{reg_dir}/{reg_file}"

    def people(val):
        if val is None or val == "" or val == []:
            return []
        items = val if isinstance(val, list) else [val]
        out = []
        for x in items:
            if x in (None, ""):
                continue
            p = pc.person(x, ctx.names)
            if p != "not set" and p not in out:
                out.append(p)
        return out

    roster_order = list(dict.fromkeys(
        pc.person(r.get("slug"), ctx.names) for r in ctx.data.get("roster", []) if r.get("slug")
    ))
    role_fields = ("accountable", "responsible", "consulted", "informed")
    seen_cols = []
    appeared = set()
    per_entry = []
    for e in entries:
        role_sets = {rf: people(e.get(rf)) for rf in role_fields}
        per_entry.append((e, role_sets))
        for rf in role_fields:
            for name in role_sets[rf]:
                appeared.add(name)
                if name not in seen_cols:
                    seen_cols.append(name)

    columns = [r for r in roster_order if r in appeared] + [c for c in seen_cols if c not in set(roster_order)]

    if not entries:
        return Filled(
            values={"total": ctx.num(0), "roles": ctx.num(0)},
            sections={
                "Matrix": ctx.t("No RACI entries recorded in `{path}` yet. Add entries to the raci register and regenerate.", path=reg_path) + "\n\n" + ctx.md_table(["Deliverable", "Role"], []).strip(),
                "Notes": f"- {ctx.t('None')}",
            },
            slots={},
            notes=[f"raci register has no entries; add entries to {reg_path}"],
        )

    role_count = len(columns)
    if not columns:
        columns = [ctx.t("Role")]

    notes = []
    rows = []
    note_lines = []
    for e, role_sets in per_entry:
        eid = e.get("id")
        deliv = pc.inline(e.get("deliverable") or ctx.t("not recorded"))
        label = f"{deliv} `{eid}`" if eid else deliv
        if not role_sets["accountable"]:
            notes.append(f"raci {eid or deliv}: accountable is not set")
        if not role_sets["responsible"]:
            notes.append(f"raci {eid or deliv}: responsible is not set")
        row = [label]
        for col in columns:
            letters = [letter for letter, rf in (("R", "responsible"), ("A", "accountable"), ("C", "consulted"), ("I", "informed")) if col in role_sets[rf]]
            row.append("/".join(letters))
        rows.append(row)
        if e.get("notes") not in (None, ""):
            prefix = f"`{eid}`: " if eid else ""
            note_lines.append(f"- {prefix}{pc.inline(e['notes'])}")

    return Filled(
        values={"total": ctx.num(len(entries)), "roles": ctx.num(role_count)},
        sections={
            "Matrix": pc.md_table([ctx.t("Deliverable"), *columns], rows, i18n=ctx.i18n).strip(),
            "Notes": "\n".join(note_lines) if note_lines else f"- {ctx.t('None')}",
        },
        slots={},
        notes=notes,
    )


@generator("gate-review")
def generate_gate_review(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    month_set = set(_window_months(w_start, w_end))
    ms_closed = set(pc.statuses(ctx.cfg, "milestones", "closed"))
    task_closed = set(pc.statuses(ctx.cfg, "tasks", "closed"))

    stage_ms = sorted(
        ((pc.to_date(m.get("due")), id_number(m.get("id")), m) for m in ctx.data.get("milestones", []) if (d := pc.to_date(m.get("due"))) is not None and w_start <= d <= w_end),
        key=lambda x: (x[0], x[1]),
    )
    stage_tasks = [t for t in ctx.data.get("tasks", []) if (d := pc.to_date(t.get("due"))) is not None and w_start <= d <= w_end]
    ms_done = sum(1 for _, _, m in stage_ms if m.get("status") in ms_closed)
    t_done = sum(1 for t in stage_tasks if t.get("status") in task_closed)
    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    budget_lines = [b for b in ctx.data.get("budget", []) if b.get("status") not in budget_closed and b.get("period") in month_set]

    results = [
        [ctx.t("Milestones due in the stage"), ctx.t("{total} ({closed} closed, {open} open)", total=ctx.num(len(stage_ms)), closed=ctx.num(ms_done), open=ctx.num(len(stage_ms) - ms_done))],
        [ctx.t("Tasks due in the stage"), ctx.t("{total} ({closed} closed, {open} open)", total=ctx.num(len(stage_tasks)), closed=ctx.num(t_done), open=ctx.num(len(stage_tasks) - t_done))],
        *_budget_totals(ctx, budget_lines),
    ]
    ms_rows = [[_id_cell(m, ctx), m.get("title") or ctx.t("not recorded"), str(m.get("due")), m.get("exit_criteria") or ctx.t("not set"), ctx.enum("task_status", m.get("status"), "not recorded")] for _, _, m in stage_ms]
    return Filled(
        values={"start": str(w_start), "end": str(w_end), "milestone": _end_milestone_label(ctx)},
        sections={
            "Stage results": ctx.md_table(["Measure", "Figure"], results).strip(),
            "Milestones": ctx.md_table(["ID", "Milestone", "Due", "Exit criteria", "Status"], ms_rows).strip(),
            **_risk_issue_tables(ctx),
        },
        slots={},
    )


@generator("acceptance-certificate")
def generate_acceptance_certificate(ctx: Ctx) -> Filled:
    goals = sorted(ctx.data.get("goals", []), key=lambda g: id_number(g.get("id")))
    rows = [[
        _id_cell(g, ctx),
        g.get("title") or ctx.t("not recorded"),
        g.get("output") or ctx.t("not recorded"),
        g.get("acceptance") or ctx.t("not set"),
        ctx.person(g.get("accepted_by")),
        str(g.get("accepted_on")) if g.get("accepted_on") else ctx.t("not accepted"),
        ctx.enum("task_status", g.get("status"), "not recorded"),
    ] for g in goals]
    accepted = sum(1 for g in goals if g.get("accepted_on"))
    notes = [f"{len(goals) - accepted} of {len(goals)} goals have no `accepted_on` date; the certificate lists them as not accepted"] if len(goals) > accepted else []
    return Filled(
        values={"goals": ctx.num(len(goals)), "accepted": ctx.num(accepted)},
        sections={"Deliverables": ctx.md_table(["ID", "Goal", "Output", "Acceptance criteria", "Acceptor", "Accepted on", "Status"], rows).strip()},
        slots={},
        notes=notes,
    )


@generator("meeting-agenda")
def generate_meeting_agenda(ctx: Ctx) -> Filled:
    dec_pending = set(pc.statuses(ctx.cfg, "decisions", "pending"))
    chg_closed = set(pc.statuses(ctx.cfg, "changes", "closed"))
    unset = ctx.t("not set")

    dec_rows = []
    for d in sorted(ctx.data.get("decisions", []), key=lambda x: id_number(x.get("id"))):
        if d.get("status") in dec_pending:
            dec_rows.append([
                _id_cell(d, ctx),
                d.get("title") or ctx.t("not recorded"),
                ctx.person(d.get("decided_by")),
                unset,
            ])
    for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id"))):
        if c.get("status") not in chg_closed:
            dec_rows.append([
                _id_cell(c, ctx),
                c.get("title") or ctx.t("not recorded"),
                ctx.person(c.get("requested_by")),
                unset,
            ])

    act_rows = [
        [
            _id_cell(a, ctx),
            a.get("text") or ctx.t("not recorded"),
            ctx.person(a.get("owner")),
            str(a.get("due")) if a.get("due") else unset,
            unset,
        ]
        for a in _open_entries(ctx, "actions")
    ]

    overdue_rows = []
    for reg in ("tasks", "milestones"):
        items = [
            (d, id_number(e.get("id")), e)
            for e in _open_entries(ctx, reg)
            if (d := pc.to_date(e.get("due"))) is not None and d < ctx.as_of
        ]
        items.sort(key=lambda x: (x[0], x[1]))
        for _, _, e in items:
            overdue_rows.append([
                _id_cell(e, ctx),
                e.get("title") or ctx.t("not recorded"),
                ctx.person(e.get("owner")),
                str(e.get("due")),
                unset,
            ])

    risk_levels = ctx.cfg.get("vocab", {}).get("risk_level") or ["low", "medium", "high"]
    high_impact = risk_levels[-1]
    risk_rows = [
        [
            _id_cell(r, ctx),
            r.get("title") or ctx.t("not recorded"),
            ctx.person(r.get("owner")),
            r.get("mitigation") or ctx.t("not recorded"),
            unset,
        ]
        for r in _open_entries(ctx, "risks")
        if r.get("impact") == high_impact
    ]

    return Filled(
        values={},
        sections={
            "Decisions needed": ctx.md_table(["ID", "Item", "Owner", "Minutes"], dec_rows).strip(),
            "Open actions": ctx.md_table(["ID", "Action", "Owner", "Due", "Minutes"], act_rows).strip(),
            "Overdue tasks and milestones": ctx.md_table(["ID", "Item", "Owner", "Due", "Minutes"], overdue_rows).strip(),
            "High risks": ctx.md_table(["ID", "Risk", "Owner", "Mitigation", "Minutes"], risk_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("meeting-minutes")
def generate_meeting_minutes(ctx: Ctx) -> Filled:
    mtg = next(e for e in ctx.data.get("meetings", []) if e.get("id") == ctx.entry)
    m_title = mtg.get("title") or ctx.t("not recorded")
    m_date = str(mtg.get("date")) if mtg.get("date") else str(ctx.as_of)
    raw_att = mtg.get("attendees") or []
    att_list = raw_att if isinstance(raw_att, list) else [raw_att]
    attendees = ", ".join(ctx.person(a) for a in att_list if a) or ctx.t("not recorded")

    dec_by_id = {d.get("id"): d for d in ctx.data.get("decisions", []) if d.get("id")}
    raw_decs = mtg.get("decisions") or []
    dec_ids = raw_decs if isinstance(raw_decs, list) else [raw_decs]
    dec_rows = []
    for did in dec_ids:
        d = dec_by_id.get(did)
        if d:
            dec_rows.append([
                _id_cell(d, ctx),
                d.get("decision") or d.get("title") or ctx.t("not recorded"),
                ctx.person(d.get("decided_by")),
            ])
        elif did:
            dec_rows.append([f"`{did}`", ctx.t("not recorded"), ctx.t("not set")])

    act_by_id = {a.get("id"): a for a in ctx.data.get("actions", []) if a.get("id")}
    raw_acts = mtg.get("actions") or []
    act_ids = [x for x in (raw_acts if isinstance(raw_acts, list) else [raw_acts]) if x]
    for a in sorted(ctx.data.get("actions", []), key=lambda x: id_number(x.get("id"))):
        if a.get("source") == ctx.entry and a.get("id") and a.get("id") not in act_ids:
            act_ids.append(a.get("id"))
    act_rows = []
    for aid in act_ids:
        a = act_by_id.get(aid)
        if a:
            act_rows.append([
                _id_cell(a, ctx),
                a.get("text") or ctx.t("not recorded"),
                ctx.person(a.get("owner")),
                str(a.get("due")) if a.get("due") else ctx.t("not set"),
            ])
        elif aid:
            act_rows.append([f"`{aid}`", ctx.t("not recorded"), ctx.t("not set"), ctx.t("not set")])

    return Filled(
        values={
            "title": m_title,
            "date": m_date,
            "id": f"`{ctx.entry}`",
            "attendees": attendees,
        },
        sections={
            "Decisions": ctx.md_table(["ID", "Decision", "Decided by"], dec_rows).strip(),
            "Actions": ctx.md_table(["ID", "Action", "Owner", "Due"], act_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("change-request")
def generate_change_request(ctx: Ctx) -> Filled:
    cr = next(e for e in ctx.data.get("changes", []) if e.get("id") == ctx.entry)
    cr_title = cr.get("title") or ctx.t("not recorded")
    cr_date = str(cr.get("date")) if cr.get("date") else str(ctx.as_of)
    cr_status = ctx.enum("change_status", cr.get("status"), "not recorded")

    dec_rows = [[
        ctx.person(cr.get("decided_by")),
        str(cr.get("decided_on")) if cr.get("decided_on") else ctx.t("not set"),
        cr_status,
    ]]

    return Filled(
        values={
            "id": ctx.entry,
            "title": cr_title,
            "requested_by": ctx.person(cr.get("requested_by")),
            "date": cr_date,
            "status": cr_status,
            "related_tasks": format_id_list(cr.get("related_tasks"), ctx.i18n),
        },
        sections={
            "Change requested": pc.inline(cr.get("description") or ctx.t("not recorded")),
            "Decision": ctx.md_table(["Decided by", "Date", "Outcome"], dec_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("client-questions")
def generate_client_questions(ctx: Ctx) -> Filled:
    open_qs = sorted(
        (q for q in ctx.data.get("questions", []) if q.get("status") == "open"),
        key=lambda q: id_number(q.get("id")),
    )
    if not open_qs:
        slot_body = f"## {ctx.t('General')}\n\n- {ctx.t('None')}"
    else:
        grouped: dict[str, list[dict]] = {}
        order: list[str] = []
        for q in open_qs:
            topic = str(q.get("topic") or "").strip() or ctx.t("General")
            if topic not in grouped:
                order.append(topic)
                grouped[topic] = []
            grouped[topic].append(q)
        blocks = []
        num = 1
        for topic in order:
            lines = [f"## {pc.inline(topic)}", ""]
            for q in grouped[topic]:
                lines.append(f"{num}. {pc.inline(q.get('text') or ctx.t('not recorded'))}")
                num += 1
            blocks.append("\n".join(lines))
        slot_body = "\n\n".join(blocks)

    return Filled(
        values={},
        sections={},
        slots={"{{topic}}": slot_body},
        notes=[],
    )
