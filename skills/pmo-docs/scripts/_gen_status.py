"""Status, delivery, exception, budget and checklist document generators."""
import calendar
import datetime

import pmo_common as pc
import snapshot
from _gen_common import (
    Ctx,
    Filled,
    _budget_amounts,
    _budget_totals,
    _open_entries,
    _risk_issue_tables,
    _shown,
    _total,
    generator,
    id_number,
    majority_month,
    partition_tasks_by_team,
    percent,
    period_milestones,
    period_tasks,
    task_sort_key_for,
)


@generator("team-checklist")
def generate_team_checklist(ctx: Ctx) -> Filled:
    tasks, notes = period_tasks(ctx)
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    task_dropped = set(task_closed) - set(task_done)
    task_blocked = pc.statuses(ctx.cfg, "tasks", "blocked")

    total = sum(1 for t in tasks if t.get("status") not in task_dropped)
    done = sum(1 for t in tasks if t.get("status") in task_done)
    pct = percent(done, total)
    blocked = sum(1 for t in tasks if t.get("status") in task_blocked)
    month = majority_month(ctx.window) if ctx.window else ctx.period
    month_title = f"{calendar.month_name[int(month[5:7])]} {month[:4]}"

    # Sort tasks by priority
    task_sort_key = task_sort_key_for(ctx.cfg)

    # Team matching
    teams_sorted, team_tasks, no_team_tasks = partition_tasks_by_team(tasks, ctx.data.get("teams", []))

    # Build slot blocks
    team_blocks = []
    for tm in teams_sorted:
        t_list = team_tasks[tm.get("id")]
        if not t_list:
            continue
        heading = tm.get("heading") or tm.get("id") or "Team"
        lead = pc.person(tm.get("owners"), ctx.names)
        output_desc = tm.get("output") or "not recorded"

        # Groups alphabetical, 'no group' last
        groups = {}
        for t in t_list:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)

        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"## {pc.inline(heading)} - {pc.inline(lead)}"]
        for g in sorted_group_names:
            lines.append(f"\n**{pc.inline(g)}**")
            for t in sorted(groups[g], key=task_sort_key):
                box = "[x]" if t.get("status") in task_done else "[ ]"
                title = t.get("title") or "not recorded"
                tid = t.get("id", "")
                prio = t.get("priority") or "not set"
                due = str(t.get("due")) if t.get("due") else "not set"
                lines.append(f"- {box} {pc.inline(title)} `{tid}` - {pc.inline(prio)} - {due}")

        lines.append(f"\n**Output:** {pc.inline(output_desc)}")
        team_blocks.append("\n".join(lines))

    if no_team_tasks:
        groups = {}
        for t in no_team_tasks:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)
        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = ["## No team - not set"]
        for g in sorted_group_names:
            lines.append(f"\n**{pc.inline(g)}**")
            for t in sorted(groups[g], key=task_sort_key):
                box = "[x]" if t.get("status") in task_done else "[ ]"
                title = t.get("title") or "not recorded"
                tid = t.get("id", "")
                prio = t.get("priority") or "not set"
                due = str(t.get("due")) if t.get("due") else "not set"
                lines.append(f"- {box} {pc.inline(title)} `{tid}` - {pc.inline(prio)} - {due}")
        lines.append("\n**Output:** not recorded")
        team_blocks.append("\n".join(lines))

    # Milestones for End-of-period target check
    window_month = majority_month(ctx.window) if ctx.window else ctx.period
    all_ms = ctx.data.get("milestones", [])
    ms_closed = pc.statuses(ctx.cfg, "milestones", "closed")
    matching_ms = []
    for m in all_ms:
        mp = m.get("period")
        due = m.get("due")
        if mp:
            if mp == window_month:
                matching_ms.append(m)
        elif due:
            d = pc.to_date(due)
            if ctx.window and d and ctx.window[0] <= d <= ctx.window[1]:
                matching_ms.append(m)
    matching_ms.sort(key=lambda m: id_number(m.get("id")))

    if matching_ms:
        ms_lines = []
        for m in matching_ms:
            box = "[x]" if m.get("status") in ms_closed else "[ ]"
            title = m.get("title") or "not recorded"
            mid = m.get("id", "")
            ms_lines.append(f"- {box} {pc.inline(title)} `{mid}`")
        ms_body = "\n".join(ms_lines)
    else:
        ms_body = "- None"

    return Filled(
        values={
            "done": str(done),
            "total": str(total),
            "pct": pct,
            "blocked": str(blocked),
            "month": month_title,
        },
        sections={
            "End-of-period target check": ms_body,
        },
        slots={
            "{{team}} - {{lead}}": "\n\n".join(team_blocks),
        },
        notes=notes,
    )


@generator("status-report")
def generate_status_report(ctx: Ctx) -> Filled:
    w_start_day = pc.week_start(ctx.cfg)
    window = ctx.window or pc.period_range(ctx.period, w_start_day)
    at = min(window[1], ctx.as_of)
    window_month = majority_month(window)

    counted, notes = period_tasks(ctx)
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    task_dropped = set(task_closed) - set(task_done)
    task_active = pc.statuses(ctx.cfg, "tasks", "active")
    task_blocked = pc.statuses(ctx.cfg, "tasks", "blocked")

    all_tasks = ctx.data.get("tasks", [])
    completed_before_count = 0
    for t in all_tasks:
        if t.get("status") in task_done:
            p = t.get("period")
            due = t.get("due")
            if p and p < window_month:
                completed_before_count += 1
            elif not p and due:
                d = pc.to_date(due)
                if d and d.strftime("%Y-%m") < window_month:
                    completed_before_count += 1

    all_milestones = ctx.data.get("milestones", [])
    all_issues = ctx.data.get("issues", [])
    all_risks = ctx.data.get("risks", [])

    if ctx.as_of > window[1]:
        def keep_raised(entry):
            d = pc.to_date(entry.get("raised"))
            return d is None or d <= window[1]

        all_issues = [i for i in all_issues if keep_raised(i)]
        all_risks = [r for r in all_risks if keep_raised(r)]

    rag_color, rag_reason = pc.rag(ctx.cfg, at, counted, all_milestones, all_issues, all_risks)

    total = sum(1 for t in counted if t.get("status") not in task_dropped)
    done = sum(1 for t in counted if t.get("status") in task_done)
    pct = round(100 * done / total) if total else 0

    values = {
        "RAG": rag_color,
        "one-sentence reason": rag_reason,
        "done": str(done),
        "total": str(total),
        "pct": str(pct),
    }

    # 1. Progress by priority
    prio_order = ctx.cfg.get("vocab", {}).get("priority_order") or []
    prio_rows = []
    for level in prio_order:
        lvl_tasks = [t for t in counted if t.get("priority") == level]
        if not lvl_tasks:
            continue
        l_total = sum(1 for t in lvl_tasks if t.get("status") not in task_dropped)
        l_done = sum(1 for t in lvl_tasks if t.get("status") in task_done)
        l_active = sum(1 for t in lvl_tasks if t.get("status") in task_active)
        l_blocked = sum(1 for t in lvl_tasks if t.get("status") in task_blocked)
        l_rag, _ = pc.rag(ctx.cfg, at, lvl_tasks, [], [], [])
        prio_rows.append([level, f"{l_done} / {l_total}", str(l_active), str(l_blocked), l_rag, "{{comment}}"])

    not_set_tasks = [t for t in counted if not t.get("priority") or t.get("priority") not in prio_order]
    if not_set_tasks:
        ns_total = sum(1 for t in not_set_tasks if t.get("status") not in task_dropped)
        ns_done = sum(1 for t in not_set_tasks if t.get("status") in task_done)
        ns_active = sum(1 for t in not_set_tasks if t.get("status") in task_active)
        ns_blocked = sum(1 for t in not_set_tasks if t.get("status") in task_blocked)
        ns_rag, _ = pc.rag(ctx.cfg, at, not_set_tasks, [], [], [])
        prio_rows.append(["not set", f"{ns_done} / {ns_total}", str(ns_active), str(ns_blocked), ns_rag, "{{comment}}"])

    progress_by_priority_body = pc.md_table(["Priority", "Done / Total", "In progress", "Blocked", "RAG", "Comment"], prio_rows).strip()

    # 2. Progress by team
    teams_sorted, team_tasks, no_team_tasks = partition_tasks_by_team(counted, ctx.data.get("teams", []))

    team_rows = []
    for tm in teams_sorted:
        t_list = team_tasks[tm.get("id")]
        if not t_list:
            continue
        heading = tm.get("heading") or tm.get("id") or "Team"
        t_total = sum(1 for t in t_list if t.get("status") not in task_dropped)
        t_done = sum(1 for t in t_list if t.get("status") in task_done)
        t_active = sum(1 for t in t_list if t.get("status") in task_active)
        t_blocked = sum(1 for t in t_list if t.get("status") in task_blocked)
        team_rows.append([heading, f"{t_done} / {t_total}", str(t_active), str(t_blocked), "{{changes}}"])

    if no_team_tasks:
        nt_total = sum(1 for t in no_team_tasks if t.get("status") not in task_dropped)
        nt_done = sum(1 for t in no_team_tasks if t.get("status") in task_done)
        nt_active = sum(1 for t in no_team_tasks if t.get("status") in task_active)
        nt_blocked = sum(1 for t in no_team_tasks if t.get("status") in task_blocked)
        team_rows.append(["No team", f"{nt_done} / {nt_total}", str(nt_active), str(nt_blocked), "{{changes}}"])

    progress_by_team_body = pc.md_table(["Team", "Done / Total", "In progress", "Blocked", "Main changes"], team_rows).strip()

    # 2b. Progress by sub-project: only when sub-projects are configured and tasks carry the field
    extra = {}
    if ctx.cfg.get("subprojects") and any(t.get("subproject") for t in counted):
        sp_rows = []
        for sp in [*ctx.cfg["subprojects"], None]:
            sp_tasks = [t for t in counted if (t.get("subproject") or None) == sp]
            if sp_tasks:
                sp_rows.append([sp or "not set", str(sum(1 for t in sp_tasks if t.get("status") not in task_dropped)),
                                str(sum(1 for t in sp_tasks if t.get("status") in task_done)),
                                str(sum(1 for t in sp_tasks if t.get("status") in task_blocked))])
        extra["Completed since last report"] = "## Progress by sub-project\n\n" + pc.md_table(["Sub-project", "Tasks", "Done", "Blocked"], sp_rows).strip()

    # 3. Planned next
    unclosed = [t for t in counted if t.get("status") not in task_closed]
    def due_sort_key(t):
        d = t.get("due")
        return (d is None or str(d).strip() == "", str(d or ""), id_number(t.get("id")))

    unclosed_sorted = sorted(unclosed, key=due_sort_key)
    if unclosed_sorted:
        pn_lines = []
        for t in unclosed_sorted:
            title = t.get("title") or "not recorded"
            tid = t.get("id", "")
            owner = pc.person(t.get("owner"), ctx.names)
            due = str(t.get("due")) if t.get("due") else "not set"
            pn_lines.append(f"- {pc.inline(title)} `{tid}` - {pc.inline(owner)} - {due}")
        planned_next_body = "\n".join(pn_lines)
    else:
        planned_next_body = "- None"

    # 4. Blockers and decisions needed
    blocker_rows = []
    blocked_tasks = [t for t in all_tasks if t.get("status") in task_blocked and t.get("status") not in task_closed]
    for t in blocked_tasks:
        tid = t.get("id") or "not set"
        item = t.get("title") or "not recorded"
        needed_from = pc.person(t.get("owner"), ctx.names)
        by_when = str(t.get("due")) if t.get("due") else "not set"
        blocker_rows.append([tid, item, needed_from, by_when])

    dec_pending = pc.statuses(ctx.cfg, "decisions", "pending")
    for d in ctx.data.get("decisions", []):
        if d.get("status") in dec_pending:
            did = d.get("id") or "not set"
            item = d.get("title") or d.get("decision") or "not recorded"
            needed_from = pc.person(d.get("decided_by"), ctx.names)
            blocker_rows.append([did, item, needed_from, "not set"])

    change_pending = pc.statuses(ctx.cfg, "changes", "pending")
    for c in ctx.data.get("changes", []):
        if c.get("status") in change_pending:
            cid = c.get("id") or "not set"
            item = c.get("title") or "not recorded"
            needed_from = pc.person(c.get("decided_by"), ctx.names)
            blocker_rows.append([cid, item, needed_from, "not set"])

    blockers_body = pc.md_table(["ID", "Item", "Needed from", "By when"], blocker_rows).strip()

    # 5. Decisions and changes
    w_start, w_end = window
    dc_rows = []
    for d in ctx.data.get("decisions", []):
        dt = pc.to_date(d.get("date"))
        if dt and w_start <= dt <= w_end:
            did = d.get("id") or "not set"
            title = d.get("title") or d.get("decision") or "not recorded"
            st = d.get("status") or "not recorded"
            dc_rows.append((dt, id_number(did), [did, title, st, str(dt)]))

    for c in ctx.data.get("changes", []):
        dt = pc.to_date(c.get("date"))
        if dt and w_start <= dt <= w_end:
            cid = c.get("id") or "not set"
            title = c.get("title") or "not recorded"
            st = c.get("status") or "not recorded"
            dc_rows.append((dt, id_number(cid), [cid, title, st, str(dt)]))

    dc_rows.sort(key=lambda x: (x[0], x[1]))
    decisions_changes_body = pc.md_table(["ID", "Title", "Status", "Date"], [r[2] for r in dc_rows]).strip()

    # 6. Milestones
    ms_closed = pc.statuses(ctx.cfg, "milestones", "closed")
    cutoff_14d = w_end + datetime.timedelta(days=14)
    ms_rows = []
    for m in ctx.data.get("milestones", []):
        mdue = pc.to_date(m.get("due"))
        st = m.get("status")
        include = False
        if st not in ms_closed:
            if mdue and mdue <= cutoff_14d:
                include = True
        else:
            if mdue and w_start <= mdue <= w_end:
                include = True

        if include:
            mid = m.get("id") or "not set"
            title = m.get("title") or "not recorded"
            due_str = str(mdue) if mdue else "not set"
            status_str = st or "not recorded"
            ms_rows.append((mdue is None, mdue, id_number(mid), [mid, title, due_str, status_str]))

    ms_rows.sort(key=lambda x: (x[0], x[1], x[2]))
    milestones_body = pc.md_table(["ID", "Milestone", "Due", "Status"], [r[3] for r in ms_rows]).strip()

    # 6b. Risks and issues: changes since the last snapshot (all open ones when there is none)
    since, found = snapshot.changes(ctx.root, ctx.cfg, ctx.as_of)
    ri_lines = []
    if since is None:
        ri_lines.append("- No snapshot yet: every open risk and issue is listed.")
        for reg in ("risks", "issues"):
            closed = pc.statuses(ctx.cfg, reg, "closed")
            ri_lines += [f"- {pc.inline(e.get('title') or 'not recorded')} `{e.get('id')}` - {pc.inline(e.get('status') or 'not recorded')}"
                         for e in (all_risks if reg == "risks" else all_issues) if e.get("status") not in closed]
    else:
        for reg in ("risks", "issues"):
            titles = {str(e.get("id")): e.get("title") or "not recorded" for e in ctx.data.get(reg, [])}
            closed = pc.statuses(ctx.cfg, reg, "closed")
            for (kind, r), rows in found.items():
                for i, old, new in rows if r == reg else ():
                    if kind == "added":
                        what = f"added, {pc.inline(new)}"
                    elif kind == "removed":
                        what = "removed from the register"
                    else:
                        what = f"{'closed' if new in closed else 'changed'} ({pc.inline(old)}->{pc.inline(new)})"
                    ri_lines.append(f"- {pc.inline(titles.get(i, 'not recorded'))} `{pc.inline(i)}` - {what}")
        if not ri_lines:
            ri_lines.append(f"- No risks or issues added, closed or changed since {since}.")
    risks_issues_body = "\n".join(ri_lines)

    # 6c. Trend: status counts in the snapshots (a week looks back four weeks, a month is its own window)
    t_start = window[0] - datetime.timedelta(days=21) if ctx.window else window[0]
    trend_rows = []
    for day, counts in snapshot.trend(ctx.root, ctx.cfg, t_start, at):
        trend_rows.append([day] + [", ".join(f"{st} {n}" for st, n in sorted(counts[r].items())) or "none" if r in counts else "not recorded" for r in snapshot.TRACKED])
    if len(trend_rows) < 2:
        trend_rows = []
    trend_body = pc.md_table(["Snapshot", "Tasks", "Risks", "Issues", "Actions"], trend_rows).strip()

    # 7. Notes on data
    notes_on_data_lines = [
        f"- RAG rule: weekly-status; overdue measured at {at}; registers read on {ctx.as_of}.",
        f"- Tasks counted: period {window_month}; completed before {window_month}: {completed_before_count}.",
        "- No git evidence used.",
    ]
    notes_on_data_body = "\n".join(notes_on_data_lines)

    return Filled(
        values=values,
        sections={
            "Progress by priority": progress_by_priority_body,
            "Progress by team": progress_by_team_body,
            "Planned next": planned_next_body,
            "Blockers and decisions needed": blockers_body,
            "Decisions and changes": decisions_changes_body,
            "Milestones": milestones_body,
            "Risks and issues: changes since last report": risks_issues_body,
            "Trend": trend_body,
            "Notes on data": notes_on_data_body,
        },
        slots={},
        notes=notes,
        extra=extra,
        optional={"Trend"},  # added in template_version 3; an older override still generates
    )


@generator("delivery-report")
def generate_delivery_report(ctx: Ctx) -> Filled:
    counted, notes = period_tasks(ctx)
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    delivered = sorted((t for t in counted if t.get("status") in task_done), key=lambda t: id_number(t.get("id")))
    dropped = sum(1 for t in counted if t.get("status") in task_closed and t.get("status") not in task_done)
    carried = sorted((t for t in counted if t.get("status") not in task_closed), key=lambda t: id_number(t.get("id")))
    total = len(counted)
    pct = round(100 * len(delivered) / total) if total else 0

    summary = f"**Planned:** {total} tasks - **Delivered:** {len(delivered)} ({pct}%) - **Dropped:** {dropped} - **Carried over:** {len(carried)}"
    if delivered:
        summary += "\n\n" + "\n".join(
            f"- {pc.inline(t.get('title') or 'not recorded')} `{t.get('id', '')}` - {pc.inline(pc.person(t.get('owner'), ctx.names))} - {t.get('due') or 'not set'}"
            for t in delivered)

    ms_rows = [[m.get("id") or "not set", m.get("title") or "not recorded", str(m.get("due") or "not set"), m.get("status") or "not recorded"]
               for m in period_milestones(ctx)]
    carry_body = "\n".join(f"- {pc.inline(t.get('title') or 'not recorded')} `{t.get('id', '')}`" for t in carried) or "- None"

    return Filled(
        values={},
        sections={
            "Summary": summary,
            "Milestones": pc.md_table(["ID", "Milestone", "Due", "Result"], ms_rows).strip(),
            "Carried to next period": carry_body,
        },
        slots={},
        notes=notes,
    )


@generator("budget-report")
def generate_budget_report(ctx: Ctx) -> Filled:
    # validation rejects a row currency when project.currency is unset, so unset means one unnamed currency and sums are safe
    currency = (ctx.cfg.get("project") or {}).get("currency")
    unit = f" {currency}" if currency else ""
    closed = pc.statuses(ctx.cfg, "budget", "closed")
    rows = sorted((r for r in ctx.data.get("budget", []) if r.get("status") not in closed), key=lambda r: id_number(r.get("id")))
    notes = []
    lines = [(r, _budget_amounts(r, ctx.cfg)) for r in rows]

    def row_cells(label_cells, amounts):
        base, appr, act, comm, forecast, variance = amounts
        return label_cells + [_shown(base), _shown(appr), _shown(act), _shown(comm), _shown(forecast), _shown(variance)]

    line_rows = [row_cells([r.get("id") or "not set", r.get("item") or "not recorded", r.get("category") or "not set"], a) for r, a in lines]

    def grouped(field, order):
        groups = {}
        for r, a in lines:
            groups.setdefault(r.get(field) or "not set", []).append(a)
        names = [n for n in order if n in groups] + sorted(n for n in groups if n not in order and n != "not set") + (["not set"] if "not set" in groups else [])
        out = []
        for n in names:
            out.append(row_cells([n], tuple(_total(a[i] for a in groups[n]) for i in range(6))))  # variance is the sum of the lines' variances
        return out

    by_category = grouped("category", ctx.cfg.get("vocab", {}).get("budget_category") or [])
    by_period = grouped("period", [])

    # RAG: whole cents, so exactly project.rag_amber_budget_over_percent over is amber without float error
    over_pct = pc.project_int(ctx.cfg, "rag_amber_budget_over_percent", 10, 0)
    approved_total = _total(a[1] for _, a in lines)
    forecast_total = _total(a[4] for _, a in lines)
    words = ctx.cfg.get("vocab", {}).get("rag") or []
    green, amber, red = (words + ["green", "amber", "red"][len(words):])[:3]
    if approved_total is None or forecast_total is None:
        rag = "not set"
        notes.append("RAG not set: " + ("no approved amount" if approved_total is None else "no actual or committed amount") + " in the budget register")
    else:
        f, a = round(forecast_total * 100), round(approved_total * 100)
        rag = green if f <= a else amber if f * 100 <= a * (100 + over_pct) else red
    if unplanned := [a for _, a in lines if a[4] is not None and a[1] is None]:
        notes.append(f"{len(unplanned)} budget line(s) have a forecast but no approved amount; they count in the forecast total only")
    total = lambda v: "not set" if v is None else _shown(v) + unit  # noqa: E731
    summary = f"**RAG:** {rag} - forecast total {total(forecast_total)} vs approved total {total(approved_total)}"

    over = [(r, a) for r, a in lines if a[5] is not None and round(a[5], 2) > 0]
    over_body = "\n".join(f"- `{r.get('id')}` {pc.inline(r.get('item') or 'not recorded')}: forecast {_shown(a[4])} vs approved {_shown(a[1])} ({_shown(a[5])} over)" for r, a in over) or "- None"

    head = ["Baseline", "Approved", "Actual", "Committed", "Forecast", "Variance"]
    return Filled(
        values={},
        sections={
            "Summary": summary,
            "Budget lines": (f"Amounts in {currency}.\n\n" if currency else "") + pc.md_table(["ID", "Item", "Category"] + head, line_rows).strip(),
            "Variance by category": pc.md_table(["Category"] + head, by_category).strip(),
            "Variance by period": pc.md_table(["Period"] + head, by_period).strip(),
            "Over budget": over_body,
        },
        slots={},
        notes=notes,
    )


@generator("exception-report")
def generate_exception_report(ctx: Ctx) -> Filled:
    today = ctx.as_of
    open_tasks = _open_entries(ctx, "tasks")
    overdue = [t for t in open_tasks if (d := pc.to_date(t.get("due"))) is not None and d < today]
    open_changes = [c for c in ctx.data.get("changes", []) if c.get("status") not in set(pc.statuses(ctx.cfg, "changes", "closed"))]
    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    amounts = [_budget_amounts(b, ctx.cfg) for b in ctx.data.get("budget", []) if b.get("status") not in budget_closed]
    approved, forecast = _total(a[1] for a in amounts), _total(a[4] for a in amounts)
    currency = (ctx.cfg.get("project") or {}).get("currency")
    over = "not provided" if approved is None or forecast is None else _shown(round(forecast - approved, 2)) + (f" {currency}" if currency else "")
    position = [
        ["Open tasks", str(len(open_tasks))],
        ["Open tasks past their due date", f"{len(overdue)}" + (": " + ", ".join(f"`{t.get('id')}`" for t in sorted(overdue, key=lambda t: id_number(t.get("id")))) if overdue else "")],
        ["Open risks", str(len(_open_entries(ctx, "risks")))],
        ["Open issues", str(len(_open_entries(ctx, "issues")))],
        ["Open changes", str(len(open_changes))],
        *_budget_totals(ctx, [b for b in ctx.data.get("budget", []) if b.get("status") not in budget_closed]),
        ["Forecast minus approved", over],
    ]
    return Filled(
        values={},
        sections={"Current position": pc.md_table(["Measure", "Figure"], position).strip(), **_risk_issue_tables(ctx)},
        slots={},
    )
