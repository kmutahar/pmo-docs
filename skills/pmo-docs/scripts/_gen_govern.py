"""Governance document generators (decision-log, stakeholder-plan, raci-matrix, gate-review, acceptance-certificate)."""
import pmo_common as pc
from _gen_common import (
    Ctx,
    Filled,
    _budget_totals,
    _end_milestone_label,
    _id_cell,
    _risk_issue_tables,
    _window_months,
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
        decision_text = d.get("decision") or d.get("title") or "not recorded"
        status = d.get("status") or "not recorded"
        date_str = str(d.get("date")) if d.get("date") else "not set"
        decided_by = pc.person(d.get("decided_by"), ctx.names)
        sum_rows.append([dec_id_code, decision_text, status, date_str, decided_by])

        context = d.get("context") or "not recorded"
        opts = d.get("options")
        if isinstance(opts, (list, tuple)):
            opts_str = ", ".join(str(x) for x in opts) if opts else "not recorded"
        elif opts:
            opts_str = str(opts)
        else:
            opts_str = "not recorded"

        consequences = d.get("consequences") or "not recorded"

        sr_items = []
        for k in ("supersedes", "related"):
            val = d.get(k)
            if isinstance(val, (list, tuple)):
                sr_items.extend(str(x) for x in val if x)
            elif val:
                sr_items.append(str(val))
        sr_str = ", ".join(f"`{x}`" for x in sr_items) if sr_items else "none"

        title = d.get("title") or "not recorded"
        dec_blocks.append(
            f"### {did} - {pc.inline(title)}\n"
            f"- **Status:** {pc.inline(status)} - **Date:** {date_str} - **Decided by:** {pc.inline(decided_by)}\n"
            f"- **Context:** {pc.inline(context)}\n"
            f"- **Decision:** {pc.inline(decision_text)}\n"
            f"- **Options considered:** {pc.inline(opts_str)}\n"
            f"- **Consequences:** {pc.inline(consequences)}\n"
            f"- **Supersedes / related:** {pc.inline(sr_str)}"
        )

    summary_table = pc.md_table(["ID", "Decision", "Status", "Date", "Decided by"], sum_rows)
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
            return 0, "Manage closely"
        if inf == top:
            return 1, "Keep satisfied"
        if intr == top:
            return 2, "Keep informed"
        if inf or intr:
            return 3, "Monitor"
        return 4, "not set"

    active_sorted = sorted(active, key=lambda s: (group_for(s)[0], id_number(s.get("id"))))
    reg_dir = ctx.cfg.get("paths", {}).get("registers", "pmo/registers")
    reg_file = ctx.cfg.get("registers", {}).get("stakeholders", {}).get("file", "stakeholders.yaml")
    reg_path = f"{reg_dir}/{reg_file}"

    notes = []
    sum_rows = []
    mat_rows = []
    for s in active_sorted:
        sid = f"`{s.get('id')}`" if s.get("id") else "not set"
        name = s.get("name") or "not recorded"
        owner = pc.person(s.get("owner"), ctx.names)
        sum_rows.append([
            sid,
            name,
            s.get("org") or "not recorded",
            s.get("role") or "not recorded",
            s.get("influence") or "not set",
            s.get("interest") or "not set",
            group_for(s)[1],
            owner,
        ])
        mat_rows.append([
            name,
            "{{message or document}}",
            s.get("channel") or "not recorded",
            s.get("cadence") or "not recorded",
            owner,
        ])

    summary_cols = ["ID", "Stakeholder", "Org", "Role", "Influence", "Interest", "Group", "Owner"]
    matrix_cols = ["Audience", "Message or document", "Channel", "Frequency", "Owner"]
    if not stakeholders:
        notes.append(f"stakeholders register has no entries; add entries to {reg_path}")
    if not active_sorted:
        summary_body = f"No active stakeholders recorded in `{reg_path}` yet. Add entries to the stakeholders register and regenerate.\n\n" + pc.md_table(summary_cols, []).strip()
    else:
        summary_body = pc.md_table(summary_cols, sum_rows).strip()

    return Filled(
        values={
            "active": str(len(active_sorted)),
            "total": str(len(stakeholders)),
            "inactive": str(inactive_count),
        },
        sections={
            "Stakeholder summary": summary_body,
            "Communication matrix": pc.md_table(matrix_cols, mat_rows).strip(),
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
            values={"total": "0", "roles": "0"},
            sections={
                "Matrix": f"No RACI entries recorded in `{reg_path}` yet. Add entries to the raci register and regenerate.\n\n" + pc.md_table(["Deliverable", "Role"], []).strip(),
                "Notes": "- None",
            },
            slots={},
            notes=[f"raci register has no entries; add entries to {reg_path}"],
        )

    role_count = len(columns)
    if not columns:
        columns = ["Role"]

    notes = []
    rows = []
    note_lines = []
    for e, role_sets in per_entry:
        eid = e.get("id")
        deliv = pc.inline(e.get("deliverable") or "not recorded")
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
        values={"total": str(len(entries)), "roles": str(role_count)},
        sections={
            "Matrix": pc.md_table(["Deliverable", *columns], rows).strip(),
            "Notes": "\n".join(note_lines) if note_lines else "- None",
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
        ["Milestones due in the stage", f"{len(stage_ms)} ({ms_done} closed, {len(stage_ms) - ms_done} open)"],
        ["Tasks due in the stage", f"{len(stage_tasks)} ({t_done} closed, {len(stage_tasks) - t_done} open)"],
        *_budget_totals(ctx, budget_lines),
    ]
    ms_rows = [[_id_cell(m), m.get("title") or "not recorded", str(m.get("due")), m.get("exit_criteria") or "not set", m.get("status") or "not recorded"] for _, _, m in stage_ms]
    return Filled(
        values={"start": str(w_start), "end": str(w_end), "milestone": _end_milestone_label(ctx)},
        sections={
            "Stage results": pc.md_table(["Measure", "Figure"], results).strip(),
            "Milestones": pc.md_table(["ID", "Milestone", "Due", "Exit criteria", "Status"], ms_rows).strip(),
            **_risk_issue_tables(ctx),
        },
        slots={},
    )


@generator("acceptance-certificate")
def generate_acceptance_certificate(ctx: Ctx) -> Filled:
    goals = sorted(ctx.data.get("goals", []), key=lambda g: id_number(g.get("id")))
    rows = [[_id_cell(g), g.get("title") or "not recorded", g.get("output") or "not recorded", g.get("acceptance") or "not set",
             pc.person(g.get("accepted_by"), ctx.names), str(g.get("accepted_on")) if g.get("accepted_on") else "not accepted",
             g.get("status") or "not recorded"] for g in goals]
    accepted = sum(1 for g in goals if g.get("accepted_on"))
    notes = [f"{len(goals) - accepted} of {len(goals)} goals have no `accepted_on` date; the certificate lists them as not accepted"] if len(goals) > accepted else []
    return Filled(
        values={"goals": str(len(goals)), "accepted": str(accepted)},
        sections={"Deliverables": pc.md_table(["ID", "Goal", "Output", "Acceptance criteria", "Acceptor", "Accepted on", "Status"], rows).strip()},
        slots={},
        notes=notes,
    )
