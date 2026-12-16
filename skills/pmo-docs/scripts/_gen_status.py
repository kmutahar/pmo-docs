"""Status, delivery, sprint review, exception, budget and checklist document generators."""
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
    if ctx.i18n is not None:
        if ctx.i18n.decimal and ctx.i18n.decimal != ".":
            pct = pct.replace(".", ctx.i18n.decimal)
        pct = ctx.i18n.digits(pct)
    blocked = sum(1 for t in tasks if t.get("status") in task_blocked)
    month = majority_month(ctx.window) if ctx.window else ctx.period
    month_title = f"{ctx.t(calendar.month_name[int(month[5:7])])} {month[:4]}"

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
        heading = tm.get("heading") or tm.get("id") or ctx.t("Team")
        lead = ctx.person(tm.get("owners"))
        output_desc = tm.get("output") or ctx.t("not recorded")

        # Groups alphabetical, 'no group' last
        groups = {}
        for t in t_list:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)

        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"## {pc.inline(heading)} - {pc.inline(lead)}"]
        for g in sorted_group_names:
            g_label = ctx.t("no group") if g == "no group" else g
            lines.append(f"\n**{pc.inline(g_label)}**")
            for t in sorted(groups[g], key=task_sort_key):
                box = "[x]" if t.get("status") in task_done else "[ ]"
                title = t.get("title") or ctx.t("not recorded")
                tid = t.get("id", "")
                prio = ctx.enum("priority_order", t.get("priority"), "not set")
                due = str(t.get("due")) if t.get("due") else ctx.t("not set")
                lines.append(f"- {box} {pc.inline(title)} `{tid}` - {pc.inline(prio)} - {due}")

        lines.append("\n" + ctx.t("**Output:** {output}", output=pc.inline(output_desc)))
        team_blocks.append("\n".join(lines))

    if no_team_tasks:
        groups = {}
        for t in no_team_tasks:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)
        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"## {ctx.t('No team')} - {ctx.t('not set')}"]
        for g in sorted_group_names:
            g_label = ctx.t("no group") if g == "no group" else g
            lines.append(f"\n**{pc.inline(g_label)}**")
            for t in sorted(groups[g], key=task_sort_key):
                box = "[x]" if t.get("status") in task_done else "[ ]"
                title = t.get("title") or ctx.t("not recorded")
                tid = t.get("id", "")
                prio = ctx.enum("priority_order", t.get("priority"), "not set")
                due = str(t.get("due")) if t.get("due") else ctx.t("not set")
                lines.append(f"- {box} {pc.inline(title)} `{tid}` - {pc.inline(prio)} - {due}")
        lines.append("\n" + ctx.t("**Output:** {output}", output=ctx.t("not recorded")))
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
            title = m.get("title") or ctx.t("not recorded")
            mid = m.get("id", "")
            ms_lines.append(f"- {box} {pc.inline(title)} `{mid}`")
        ms_body = "\n".join(ms_lines)
    else:
        ms_body = f"- {ctx.t('None')}"

    return Filled(
        values={
            "done": ctx.num(done),
            "total": ctx.num(total),
            "pct": pct,
            "blocked": ctx.num(blocked),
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

    rag_color, rag_reason = pc.rag(ctx.cfg, at, counted, all_milestones, all_issues, all_risks, i18n=ctx.i18n)

    total = sum(1 for t in counted if t.get("status") not in task_dropped)
    done = sum(1 for t in counted if t.get("status") in task_done)
    pct = round(100 * done / total) if total else 0

    values = {
        "RAG": ctx.enum("rag", rag_color),
        "one-sentence reason": rag_reason,
        "done": ctx.num(done),
        "total": ctx.num(total),
        "pct": ctx.num(pct),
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
        prio_rows.append([ctx.enum("priority_order", level), f"{ctx.num(l_done)} / {ctx.num(l_total)}", ctx.num(l_active), ctx.num(l_blocked), ctx.enum("rag", l_rag), "{{comment}}"])

    not_set_tasks = [t for t in counted if not t.get("priority") or t.get("priority") not in prio_order]
    if not_set_tasks:
        ns_total = sum(1 for t in not_set_tasks if t.get("status") not in task_dropped)
        ns_done = sum(1 for t in not_set_tasks if t.get("status") in task_done)
        ns_active = sum(1 for t in not_set_tasks if t.get("status") in task_active)
        ns_blocked = sum(1 for t in not_set_tasks if t.get("status") in task_blocked)
        ns_rag, _ = pc.rag(ctx.cfg, at, not_set_tasks, [], [], [])
        prio_rows.append([ctx.t("not set"), f"{ctx.num(ns_done)} / {ctx.num(ns_total)}", ctx.num(ns_active), ctx.num(ns_blocked), ctx.enum("rag", ns_rag), "{{comment}}"])

    progress_by_priority_body = ctx.md_table(["Priority", "Done / Total", "In progress", "Blocked", "RAG", "Comment"], prio_rows).strip()

    # 2. Progress by team
    teams_sorted, team_tasks, no_team_tasks = partition_tasks_by_team(counted, ctx.data.get("teams", []))

    team_rows = []
    for tm in teams_sorted:
        t_list = team_tasks[tm.get("id")]
        if not t_list:
            continue
        heading = tm.get("heading") or tm.get("id") or ctx.t("Team")
        t_total = sum(1 for t in t_list if t.get("status") not in task_dropped)
        t_done = sum(1 for t in t_list if t.get("status") in task_done)
        t_active = sum(1 for t in t_list if t.get("status") in task_active)
        t_blocked = sum(1 for t in t_list if t.get("status") in task_blocked)
        team_rows.append([heading, f"{ctx.num(t_done)} / {ctx.num(t_total)}", ctx.num(t_active), ctx.num(t_blocked), "{{changes}}"])

    if no_team_tasks:
        nt_total = sum(1 for t in no_team_tasks if t.get("status") not in task_dropped)
        nt_done = sum(1 for t in no_team_tasks if t.get("status") in task_done)
        nt_active = sum(1 for t in no_team_tasks if t.get("status") in task_active)
        nt_blocked = sum(1 for t in no_team_tasks if t.get("status") in task_blocked)
        team_rows.append([ctx.t("No team"), f"{ctx.num(nt_done)} / {ctx.num(nt_total)}", ctx.num(nt_active), ctx.num(nt_blocked), "{{changes}}"])

    progress_by_team_body = ctx.md_table(["Team", "Done / Total", "In progress", "Blocked", "Main changes"], team_rows).strip()

    # 2b. Progress by sub-project: only when sub-projects are configured and tasks carry the field
    extra = {}
    if ctx.cfg.get("subprojects") and any(t.get("subproject") for t in counted):
        sp_rows = []
        for sp in [*ctx.cfg["subprojects"], None]:
            sp_tasks = [t for t in counted if (t.get("subproject") or None) == sp]
            if sp_tasks:
                sp_rows.append([sp or ctx.t("not set"), ctx.num(sum(1 for t in sp_tasks if t.get("status") not in task_dropped)),
                                ctx.num(sum(1 for t in sp_tasks if t.get("status") in task_done)),
                                ctx.num(sum(1 for t in sp_tasks if t.get("status") in task_blocked))])
        extra["Completed since last report"] = f"## {ctx.t('Progress by sub-project')}\n\n" + ctx.md_table(["Sub-project", "Tasks", "Done", "Blocked"], sp_rows).strip()

    # 3. Planned next
    unclosed = [t for t in counted if t.get("status") not in task_closed]
    def due_sort_key(t):
        d = t.get("due")
        return (d is None or str(d).strip() == "", str(d or ""), id_number(t.get("id")))

    unclosed_sorted = sorted(unclosed, key=due_sort_key)
    if unclosed_sorted:
        pn_lines = []
        for t in unclosed_sorted:
            title = t.get("title") or ctx.t("not recorded")
            tid = t.get("id", "")
            owner = ctx.person(t.get("owner"))
            due = str(t.get("due")) if t.get("due") else ctx.t("not set")
            pn_lines.append(f"- {pc.inline(title)} `{tid}` - {pc.inline(owner)} - {due}")
        planned_next_body = "\n".join(pn_lines)
    else:
        planned_next_body = f"- {ctx.t('None')}"

    # 4. Blockers and decisions needed
    blocker_rows = []
    blocked_tasks = [t for t in all_tasks if t.get("status") in task_blocked and t.get("status") not in task_closed]
    for t in blocked_tasks:
        tid = t.get("id") or ctx.t("not set")
        item = t.get("title") or ctx.t("not recorded")
        needed_from = ctx.person(t.get("owner"))
        by_when = str(t.get("due")) if t.get("due") else ctx.t("not set")
        blocker_rows.append([tid, item, needed_from, by_when])

    dec_pending = pc.statuses(ctx.cfg, "decisions", "pending")
    for d in ctx.data.get("decisions", []):
        if d.get("status") in dec_pending:
            did = d.get("id") or ctx.t("not set")
            item = d.get("title") or d.get("decision") or ctx.t("not recorded")
            needed_from = ctx.person(d.get("decided_by"))
            blocker_rows.append([did, item, needed_from, ctx.t("not set")])

    change_pending = pc.statuses(ctx.cfg, "changes", "pending")
    for c in ctx.data.get("changes", []):
        if c.get("status") in change_pending:
            cid = c.get("id") or ctx.t("not set")
            item = c.get("title") or ctx.t("not recorded")
            needed_from = ctx.person(c.get("decided_by"))
            blocker_rows.append([cid, item, needed_from, ctx.t("not set")])

    blockers_body = ctx.md_table(["ID", "Item", "Needed from", "By when"], blocker_rows).strip()

    # 5. Decisions and changes
    w_start, w_end = window
    dc_rows = []
    for d in ctx.data.get("decisions", []):
        dt = pc.to_date(d.get("date"))
        if dt and w_start <= dt <= w_end:
            did = d.get("id") or ctx.t("not set")
            title = d.get("title") or d.get("decision") or ctx.t("not recorded")
            st = ctx.enum("decision_status", d.get("status"), "not recorded")
            dc_rows.append((dt, id_number(did), [did, title, st, str(dt)]))

    for c in ctx.data.get("changes", []):
        dt = pc.to_date(c.get("date"))
        if dt and w_start <= dt <= w_end:
            cid = c.get("id") or ctx.t("not set")
            title = c.get("title") or ctx.t("not recorded")
            st = ctx.enum("change_status", c.get("status"), "not recorded")
            dc_rows.append((dt, id_number(cid), [cid, title, st, str(dt)]))

    dc_rows.sort(key=lambda x: (x[0], x[1]))
    decisions_changes_body = ctx.md_table(["ID", "Title", "Status", "Date"], [r[2] for r in dc_rows]).strip()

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
            mid = m.get("id") or ctx.t("not set")
            title = m.get("title") or ctx.t("not recorded")
            due_str = str(mdue) if mdue else ctx.t("not set")
            status_str = ctx.enum("task_status", st, "not recorded")
            ms_rows.append((mdue is None, mdue, id_number(mid), [mid, title, due_str, status_str]))

    ms_rows.sort(key=lambda x: (x[0], x[1], x[2]))
    milestones_body = ctx.md_table(["ID", "Milestone", "Due", "Status"], [r[3] for r in ms_rows]).strip()

    # 6b. Risks and issues: changes since the last snapshot (all open ones when there is none)
    since, found = snapshot.changes(ctx.root, ctx.cfg, ctx.as_of)
    ri_lines = []
    if since is None:
        ri_lines.append(ctx.t("- No snapshot yet: every open risk and issue is listed."))
        for reg, vocab_name in (("risks", "risk_status"), ("issues", "issue_status")):
            closed = pc.statuses(ctx.cfg, reg, "closed")
            ri_lines += [f"- {pc.inline(e.get('title') or ctx.t('not recorded'))} `{e.get('id')}` - {pc.inline(ctx.enum(vocab_name, e.get('status'), 'not recorded'))}"
                         for e in (all_risks if reg == "risks" else all_issues) if e.get("status") not in closed]
    else:
        for reg, vocab_name in (("risks", "risk_status"), ("issues", "issue_status")):
            titles = {str(e.get("id")): e.get("title") or ctx.t("not recorded") for e in ctx.data.get(reg, [])}
            closed = pc.statuses(ctx.cfg, reg, "closed")
            for (kind, r), rows in found.items():
                for i, old, new in rows if r == reg else ():
                    if kind == "added":
                        what = ctx.t("added, {status}", status=pc.inline(ctx.enum(vocab_name, new)))
                    elif kind == "removed":
                        what = ctx.t("removed from the register")
                    elif new in closed:
                        what = ctx.t("closed ({old}->{new})", old=pc.inline(ctx.enum(vocab_name, old)), new=pc.inline(ctx.enum(vocab_name, new)))
                    else:
                        what = ctx.t("changed ({old}->{new})", old=pc.inline(ctx.enum(vocab_name, old)), new=pc.inline(ctx.enum(vocab_name, new)))
                    ri_lines.append(f"- {pc.inline(titles.get(i, ctx.t('not recorded')))} `{pc.inline(i)}` - {what}")
        if not ri_lines:
            ri_lines.append(ctx.t("- No risks or issues added, closed or changed since {since}.", since=since))
    risks_issues_body = "\n".join(ri_lines)

    # 6c. Trend: status counts in the snapshots (a week looks back four weeks, a month is its own window)
    t_start = window[0] - datetime.timedelta(days=21) if ctx.window else window[0]
    trend_rows = []
    vocab_for_reg = {"tasks": "task_status", "risks": "risk_status", "issues": "issue_status", "actions": "action_status"}
    for day, counts in snapshot.trend(ctx.root, ctx.cfg, t_start, at):
        trend_rows.append([day] + [", ".join(f"{ctx.enum(vocab_for_reg.get(r, ''), st)} {ctx.num(n)}" for st, n in sorted(counts[r].items())) or ctx.t("none") if r in counts else ctx.t("not recorded") for r in snapshot.TRACKED])
    if len(trend_rows) < 2:
        trend_rows = []
    trend_body = ctx.md_table(["Snapshot", "Tasks", "Risks", "Issues", "Actions"], trend_rows).strip()

    # 7. Notes on data
    notes_on_data_lines = [
        ctx.t("- RAG rule: weekly-status; overdue measured at {at}; registers read on {as_of}.", at=at, as_of=ctx.as_of),
        ctx.t("- Tasks counted: period {month}; completed before {month}: {count}.", month=window_month, count=ctx.num(completed_before_count)),
        ctx.t("- No git evidence used."),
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

    summary = ctx.t(
        "**Planned:** {total} tasks - **Delivered:** {delivered} ({pct}%) - **Dropped:** {dropped} - **Carried over:** {carried}",
        total=ctx.num(total),
        delivered=ctx.num(len(delivered)),
        pct=ctx.num(pct),
        dropped=ctx.num(dropped),
        carried=ctx.num(len(carried)),
    )
    if delivered:
        summary += "\n\n" + "\n".join(
            f"- {pc.inline(t.get('title') or ctx.t('not recorded'))} `{t.get('id', '')}` - {pc.inline(ctx.person(t.get('owner')))} - {t.get('due') or ctx.t('not set')}"
            for t in delivered)

    ms_rows = [[m.get("id") or ctx.t("not set"), m.get("title") or ctx.t("not recorded"), str(m.get("due")) if m.get("due") else ctx.t("not set"), ctx.enum("task_status", m.get("status"), "not recorded")]
               for m in period_milestones(ctx)]
    carry_body = "\n".join(f"- {pc.inline(t.get('title') or ctx.t('not recorded'))} `{t.get('id', '')}`" for t in carried) or f"- {ctx.t('None')}"

    return Filled(
        values={},
        sections={
            "Summary": summary,
            "Milestones": ctx.md_table(["ID", "Milestone", "Due", "Result"], ms_rows).strip(),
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
        return label_cells + [_shown(base, ctx.i18n), _shown(appr, ctx.i18n), _shown(act, ctx.i18n), _shown(comm, ctx.i18n), _shown(forecast, ctx.i18n), _shown(variance, ctx.i18n)]

    line_rows = [row_cells([r.get("id") or ctx.t("not set"), r.get("item") or ctx.t("not recorded"), ctx.enum("budget_category", r.get("category"), "not set")], a) for r, a in lines]

    def grouped(field, order, vocab_name=None):
        groups = {}
        for r, a in lines:
            groups.setdefault(r.get(field) or "not set", []).append(a)
        names = [n for n in order if n in groups] + sorted(n for n in groups if n not in order and n != "not set") + (["not set"] if "not set" in groups else [])
        out = []
        for n in names:
            label = ctx.t("not set") if n == "not set" else (ctx.enum(vocab_name, n) if vocab_name else n)
            out.append(row_cells([label], tuple(_total(a[i] for a in groups[n]) for i in range(6))))  # variance is the sum of the lines' variances
        return out

    by_category = grouped("category", ctx.cfg.get("vocab", {}).get("budget_category") or [], "budget_category")
    by_period = grouped("period", [])

    # RAG: whole cents, so exactly project.rag_amber_budget_over_percent over is amber without float error
    over_pct = pc.project_int(ctx.cfg, "rag_amber_budget_over_percent", 10, 0)
    approved_total = _total(a[1] for _, a in lines)
    forecast_total = _total(a[4] for _, a in lines)
    words = ctx.cfg.get("vocab", {}).get("rag") or []
    green, amber, red = (words + ["green", "amber", "red"][len(words):])[:3]
    if approved_total is None or forecast_total is None:
        rag = ctx.t("not set")
        notes.append("RAG not set: " + ("no approved amount" if approved_total is None else "no actual or committed amount") + " in the budget register")
    else:
        f, a = round(forecast_total * 100), round(approved_total * 100)
        rag = ctx.enum("rag", green if f <= a else amber if f * 100 <= a * (100 + over_pct) else red)
    if unplanned := [a for _, a in lines if a[4] is not None and a[1] is None]:
        notes.append(f"{len(unplanned)} budget line(s) have a forecast but no approved amount; they count in the forecast total only")
    total = lambda v: ctx.t("not set") if v is None else _shown(v, ctx.i18n) + unit  # noqa: E731
    summary = ctx.t("**RAG:** {rag} - forecast total {forecast} vs approved total {approved}", rag=rag, forecast=total(forecast_total), approved=total(approved_total))

    over = [(r, a) for r, a in lines if a[5] is not None and round(a[5], 2) > 0]
    over_body = "\n".join(
        ctx.t("- `{id}` {item}: forecast {forecast} vs approved {approved} ({over} over)",
              id=r.get("id"), item=pc.inline(r.get("item") or ctx.t("not recorded")),
              forecast=_shown(a[4], ctx.i18n), approved=_shown(a[1], ctx.i18n), over=_shown(a[5], ctx.i18n))
        for r, a in over
    ) or f"- {ctx.t('None')}"

    head = ["Baseline", "Approved", "Actual", "Committed", "Forecast", "Variance"]
    return Filled(
        values={},
        sections={
            "Summary": summary,
            "Budget lines": (ctx.t("Amounts in {currency}.", currency=currency) + "\n\n" if currency else "") + ctx.md_table(["ID", "Item", "Category"] + head, line_rows).strip(),
            "Variance by category": ctx.md_table(["Category"] + head, by_category).strip(),
            "Variance by period": ctx.md_table(["Period"] + head, by_period).strip(),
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
    over = ctx.t("not provided") if approved is None or forecast is None else _shown(round(forecast - approved, 2), ctx.i18n) + (f" {currency}" if currency else "")
    position = [
        [ctx.t("Open tasks"), ctx.num(len(open_tasks))],
        [ctx.t("Open tasks past their due date"), ctx.num(len(overdue)) + (": " + ", ".join(f"`{t.get('id')}`" for t in sorted(overdue, key=lambda t: id_number(t.get("id")))) if overdue else "")],
        [ctx.t("Open risks"), ctx.num(len(_open_entries(ctx, "risks")))],
        [ctx.t("Open issues"), ctx.num(len(_open_entries(ctx, "issues")))],
        [ctx.t("Open changes"), ctx.num(len(open_changes))],
        *_budget_totals(ctx, [b for b in ctx.data.get("budget", []) if b.get("status") not in budget_closed]),
        [ctx.t("Forecast minus approved"), over],
    ]
    return Filled(
        values={},
        sections={"Current position": ctx.md_table(["Measure", "Figure"], position).strip(), **_risk_issue_tables(ctx)},
        slots={},
    )


@generator("sprint-review")
def generate_sprint_review(ctx: Ctx) -> Filled:
    tasks, notes = period_tasks(ctx)
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    sort_key = task_sort_key_for(ctx.cfg)

    delivered = [t for t in tasks if t.get("status") in task_done]
    dropped = [t for t in tasks if t.get("status") in task_closed and t.get("status") not in task_done]
    carried = [t for t in tasks if t.get("status") not in task_closed]
    total = len(tasks)
    pct = percent(len(delivered), total)

    summary_body = ctx.t(
        "**Planned:** {total} tasks - **Delivered:** {delivered} ({pct}%) - **Dropped:** {dropped} - **Carried over:** {carried}",
        total=ctx.num(total),
        delivered=ctx.num(len(delivered)),
        pct=ctx.num(pct),
        dropped=ctx.num(len(dropped)),
        carried=ctx.num(len(carried)),
    )

    # Goal progress: every task linked to the goal in any period, dropped ones left out (as in project-plan)
    task_dropped = set(task_closed) - set(task_done)
    all_tasks = [t for t in ctx.data.get("tasks", []) if t.get("status") not in task_dropped]
    goal_rows = []
    for g in sorted(ctx.data.get("goals", []), key=lambda x: id_number(x.get("id"))):
        gid = g.get("id")
        g_tasks = [t for t in all_tasks if t.get("goal") == gid]
        g_done = sum(1 for t in g_tasks if t.get("status") in task_done)
        task_progress = f"{ctx.num(g_done)}/{ctx.num(len(g_tasks))}" if g_tasks else ctx.t("none")
        goal_rows.append([
            f"`{gid}`" if gid else ctx.t("not set"),
            g.get("title") or ctx.t("not recorded"),
            g.get("output") or ctx.t("not recorded"),
            task_progress,
            str(g.get("accepted_on")) if g.get("accepted_on") else ctx.t("not accepted"),
            ctx.enum("task_status", g.get("status"), "not recorded"),
        ])

    # Completed tasks for the period
    completed_rows = []
    for t in sorted(delivered, key=sort_key):
        tid = t.get("id")
        completed_rows.append([
            f"`{tid}`" if tid else ctx.t("not set"),
            t.get("title") or ctx.t("not recorded"),
            f"`{t.get('goal')}`" if t.get("goal") else ctx.t("none"),
            ctx.person(t.get("owner")),
            ctx.enum("task_status", t.get("status"), "not recorded"),
        ])

    # Carried-over tasks for the period
    carried_rows = []
    for t in sorted(carried, key=sort_key):
        tid = t.get("id")
        carried_rows.append([
            f"`{tid}`" if tid else ctx.t("not set"),
            t.get("title") or ctx.t("not recorded"),
            f"`{t.get('goal')}`" if t.get("goal") else ctx.t("none"),
            ctx.person(t.get("owner")),
            str(t.get("due")) if t.get("due") else ctx.t("not set"),
            ctx.enum("task_status", t.get("status"), "not recorded"),
        ])

    # Open issues and open changes
    ic_rows = []
    for i in sorted(_open_entries(ctx, "issues"), key=lambda x: id_number(x.get("id"))):
        iid = i.get("id")
        ic_rows.append([
            f"`{iid}`" if iid else ctx.t("not set"),
            i.get("title") or ctx.t("not recorded"),
            ctx.person(i.get("owner")),
            ctx.enum("issue_status", i.get("status"), "not recorded"),
        ])
    change_closed = set(pc.statuses(ctx.cfg, "changes", "closed"))
    for c in sorted(
        (e for e in ctx.data.get("changes", []) if e.get("status") not in change_closed),
        key=lambda x: id_number(x.get("id")),
    ):
        cid = c.get("id")
        ic_rows.append([
            f"`{cid}`" if cid else ctx.t("not set"),
            c.get("title") or ctx.t("not recorded"),
            ctx.t("not set"),  # the changes register has no owner; a requester is not one
            ctx.enum("change_status", c.get("status"), "not recorded"),
        ])

    return Filled(
        values={},
        sections={
            "Summary": summary_body,
            "Goal progress": ctx.md_table(["ID", "Goal", "Output", "Tasks", "Accepted on", "Status"], goal_rows).strip(),
            "Completed tasks": ctx.md_table(["ID", "Task", "Goal", "Owner", "Status"], completed_rows).strip(),
            "Carried over": ctx.md_table(["ID", "Task", "Goal", "Owner", "Due", "Status"], carried_rows).strip(),
            "Open issues and changes": ctx.md_table(["ID", "Title", "Owner", "Status"], ic_rows).strip(),
        },
        slots={},
        notes=notes,
    )


def _plain_bullets(items: list[str], ctx: Ctx, limit: int | None = 5) -> str:
    chosen = items[:limit] if limit is not None else items
    return "\n".join(f"- {pc.inline(x)}" for x in chosen) if chosen else f"- {ctx.t('None')}"


@generator("client-summary")
def generate_client_summary(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    tasks, notes = period_tasks(ctx)
    sort_key = task_sort_key_for(ctx.cfg)
    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    ms_closed = set(pc.statuses(ctx.cfg, "milestones", "closed"))

    delivered = [t.get("title") or ctx.t("not recorded") for t in sorted(tasks, key=sort_key) if t.get("status") in task_done]
    for m in sorted(ctx.data.get("milestones", []), key=lambda x: (not x.get("due"), str(x.get("due") or ""), id_number(x.get("id")))):
        d = pc.to_date(m.get("due"))
        if m.get("status") in task_done and d is not None and w_start <= d <= w_end:  # milestones use the task statuses
            delivered.append(m.get("title") or ctx.t("not recorded"))

    # Milestones first, then tasks; work already past its date is not "coming next", so it is noted instead
    task_closed = set(pc.statuses(ctx.cfg, "tasks", "closed"))
    upcoming = sorted((m for m in ctx.data.get("milestones", []) if m.get("status") not in ms_closed),
                      key=lambda x: (not x.get("due"), str(x.get("due") or ""), id_number(x.get("id"))))
    upcoming += [t for t in sorted(tasks, key=sort_key) if t.get("status") not in task_closed]
    coming, overdue = [], []
    for e in upcoming:
        title = e.get("title") or ctx.t("not recorded")
        d = pc.to_date(e.get("due"))
        if d is not None and d < ctx.as_of:
            overdue.append(f"{title} ({d})")
        else:
            coming.append(f"{title} - {e.get('due') or e.get('period') or ctx.t('not set')}")
    if overdue:
        notes.append("overdue, left out of Coming next (say so in plain words under Open questions): " + ", ".join(overdue))

    dec_pending = set(pc.statuses(ctx.cfg, "decisions", "pending"))
    chg_closed = set(pc.statuses(ctx.cfg, "changes", "closed"))
    need = [
        d.get("title") or ctx.t("not recorded")
        for d in sorted(ctx.data.get("decisions", []), key=lambda x: id_number(x.get("id")))
        if d.get("status") in dec_pending
    ] + [
        c.get("title") or ctx.t("not recorded")
        for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id")))
        if c.get("status") not in chg_closed
    ]

    chg_accepted = set(pc.statuses(ctx.cfg, "changes", "accepted"))
    agreed = []
    for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id"))):
        if c.get("status") in chg_accepted:
            cd = pc.to_date(c.get("decided_on") or c.get("date"))
            if cd is not None and w_start <= cd <= w_end:
                agreed.append(c.get("title") or ctx.t("not recorded"))

    risk_levels = ctx.cfg.get("vocab", {}).get("risk_level") or ["low", "medium", "high"]
    high_impact = risk_levels[-1]
    high_risks = [r for r in _open_entries(ctx, "risks") if r.get("impact") == high_impact]
    if high_risks:
        notes.append(f"{len(high_risks)} open high-impact risks (describe in plain words under Open questions): " + ", ".join(str(r.get("title") or r.get("id")) for r in high_risks))

    return Filled(
        values={},
        sections={
            "Delivered": _plain_bullets(delivered, ctx, limit=5),
            "Coming next": _plain_bullets(coming, ctx, limit=5),
            "What we need from you": _plain_bullets(need, ctx, limit=None),
            "Changes agreed": _plain_bullets(agreed, ctx, limit=None),
        },
        slots={},
        notes=notes,
    )


@generator("stakeholder-update")
def generate_stakeholder_update(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    tasks, notes = period_tasks(ctx)
    sort_key = task_sort_key_for(ctx.cfg)
    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    task_closed = set(pc.statuses(ctx.cfg, "tasks", "closed"))
    task_blocked = set(pc.statuses(ctx.cfg, "tasks", "blocked"))
    ms_closed = set(pc.statuses(ctx.cfg, "milestones", "closed"))

    done = [t.get("title") or ctx.t("not recorded") for t in sorted(tasks, key=sort_key) if t.get("status") in task_done]
    for m in sorted(ctx.data.get("milestones", []), key=lambda x: (not x.get("due"), str(x.get("due") or ""), id_number(x.get("id")))):
        d = pc.to_date(m.get("due"))
        if m.get("status") in task_done and d is not None and w_start <= d <= w_end:  # milestones use the task statuses
            done.append(m.get("title") or ctx.t("not recorded"))

    nxt = []
    for m in sorted(ctx.data.get("milestones", []), key=lambda x: (not x.get("due"), str(x.get("due") or ""), id_number(x.get("id")))):
        if m.get("status") not in ms_closed:
            nxt.append(m.get("title") or ctx.t("not recorded"))
    for t in sorted(tasks, key=sort_key):
        if t.get("status") not in task_closed:
            nxt.append(t.get("title") or ctx.t("not recorded"))

    dec_pending = set(pc.statuses(ctx.cfg, "decisions", "pending"))
    chg_closed = set(pc.statuses(ctx.cfg, "changes", "closed"))
    needs = [
        d.get("title") or ctx.t("not recorded")
        for d in sorted(ctx.data.get("decisions", []), key=lambda x: id_number(x.get("id")))
        if d.get("status") in dec_pending
    ] + [
        c.get("title") or ctx.t("not recorded")
        for c in sorted(ctx.data.get("changes", []), key=lambda x: id_number(x.get("id")))
        if c.get("status") not in chg_closed
    ] + [
        t.get("title") or ctx.t("not recorded")
        for t in sorted(_open_entries(ctx, "tasks"), key=sort_key)
        if t.get("status") in task_blocked
    ]

    risk_levels = ctx.cfg.get("vocab", {}).get("risk_level") or ["low", "medium", "high"]
    high_impact = risk_levels[-1]
    sev_levels = ctx.cfg.get("vocab", {}).get("issue_severity") or ["low", "medium", "high", "critical"]
    top_sevs = set(sev_levels[-2:])
    risks_issues = [
        r.get("title") or ctx.t("not recorded")
        for r in _open_entries(ctx, "risks")
        if r.get("impact") == high_impact
    ] + [
        i.get("title") or ctx.t("not recorded")
        for i in _open_entries(ctx, "issues")
        if i.get("severity") in top_sevs
    ]

    return Filled(
        values={},
        sections={
            "Done": _plain_bullets(done, ctx, limit=5),
            "Next": _plain_bullets(nxt, ctx, limit=5),
            "Needs your decision": _plain_bullets(needs, ctx, limit=5),
            "Risks you should know about": _plain_bullets(risks_issues, ctx, limit=5),
        },
        slots={},
        notes=notes,
    )
