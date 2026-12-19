"""Planning and executing document generators (project-plan, scope-wbs, work-order, stage-plan, capacity-plan, go-live-plan, weekly-plan, roadmap, quality-plan)."""
import re

import pmo_common as pc
from _gen_common import (
    Ctx,
    Filled,
    _budget_amounts,
    _id_cell,
    _open_entries,
    _owner_slugs,
    _window_months,
    code_list,
    format_id_list,
    generator,
    id_number,
    majority_month,
    partition_tasks_by_team,
    task_sort_key_for,
    waiting_on_map,
)


@generator("project-plan")
def generate_project_plan(ctx: Ctx) -> Filled:
    # 1. Team
    roster = ctx.data.get("roster", [])
    team_rows = []
    for r in roster:
        role = r.get("role") or ctx.t("not set")
        name = r.get("name") or r.get("slug") or ctx.t("not set")
        team_rows.append([role, name])
    team_body = ctx.md_table(["Role", "Name"], team_rows).strip()

    # 2. Goals
    goals = sorted(ctx.data.get("goals", []), key=lambda p: id_number(p.get("id")))
    goal_blocks = []
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_dropped = set(pc.statuses(ctx.cfg, "tasks", "closed")) - set(task_done)
    for p in goals:
        pid = p.get("id", "")
        title = p.get("title") or ctx.t("not recorded")
        objectives = p.get("objectives")
        goal_lines = []
        if isinstance(objectives, (list, tuple)):
            for g in objectives:
                if g:
                    goal_lines.append(f"- {pc.inline(g)}")
        elif objectives:
            goal_lines.append(f"- {pc.inline(objectives)}")
        if not goal_lines:
            goal_lines.append(f"- {ctx.t('not recorded')}")
        goals_text = "\n".join(goal_lines)

        output = p.get("output") or ctx.t("not recorded")
        dep_str = format_id_list(p.get("depends_on"), ctx.i18n)
        owner = ctx.person(p.get("owner"))
        acceptance = p.get("acceptance") or ctx.t("not recorded")
        status = ctx.enum("task_status", p.get("status"), "not recorded")
        due = str(p.get("due")) if p.get("due") else ctx.t("not set")
        linked = [t for t in ctx.data.get("tasks", []) if t.get("goal") == pid and t.get("status") not in task_dropped]
        tasks_line = ctx.t("**Tasks:** {done} of {total} done", done=ctx.num(sum(1 for t in linked if t.get("status") in task_done)), total=ctx.num(len(linked))) + "\n" if linked else ""

        block = (
            f"### {pid} - {pc.inline(title)}\n"
            f"{goals_text}\n\n"
            + ctx.t("**Output:** {output}", output=pc.inline(output)) + "\n"
            + ctx.t("**Depends on:** {depends}", depends=dep_str) + "\n"
            + ctx.t("**Owner:** {owner}", owner=pc.inline(owner)) + "\n"
            + tasks_line
            + ctx.t("**Acceptance criteria:** {acceptance}", acceptance=pc.inline(acceptance)) + "\n"
            + ctx.t("**Status:** {status} - **Due:** {due}", status=pc.inline(status), due=due)
        )
        goal_blocks.append(block)
    goals_body = "\n\n".join(goal_blocks) if goal_blocks else f"- {ctx.t('None')}"

    # 3. Team assignments
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    all_tasks = ctx.data.get("tasks", [])
    open_tasks = [t for t in all_tasks if t.get("status") not in task_closed]

    task_sort_key = task_sort_key_for(ctx.cfg)
    waiting = waiting_on_map(ctx)

    def _task_bullet(t):
        title = t.get("title") or ctx.t("not recorded")
        tid = t.get("id", "")
        waits = waiting.get(tid) or []
        suffix = f" ({ctx.t('blocked by {ids}', ids=format_id_list(waits, ctx.i18n))})" if waits else ""
        return f"- {pc.inline(title)} `{tid}`{suffix}"

    teams_sorted, team_tasks, no_team_tasks = partition_tasks_by_team(open_tasks, ctx.data.get("teams", []))

    team_blocks = []
    for tm in teams_sorted:
        t_list = team_tasks[tm.get("id")]
        if not t_list:
            continue
        heading = tm.get("heading") or tm.get("id") or ctx.t("Team")
        lead = ctx.person(tm.get("owners"))
        output_desc = tm.get("output") or ctx.t("not recorded")

        groups = {}
        for t in t_list:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)

        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"### {pc.inline(heading)} - {pc.inline(lead)}"]
        for g in sorted_group_names:
            g_label = ctx.t("no group") if g == "no group" else g
            lines.append(f"\n**{pc.inline(g_label)}**")
            for t in sorted(groups[g], key=task_sort_key):
                lines.append(_task_bullet(t))
        lines.append("\n" + ctx.t("**Output:** {output}", output=pc.inline(output_desc)))
        team_blocks.append("\n".join(lines))

    if no_team_tasks:
        groups = {}
        for t in no_team_tasks:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)
        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"### {ctx.t('No team')} - {ctx.t('not set')}"]
        for g in sorted_group_names:
            g_label = ctx.t("no group") if g == "no group" else g
            lines.append(f"\n**{pc.inline(g_label)}**")
            for t in sorted(groups[g], key=task_sort_key):
                lines.append(_task_bullet(t))
        lines.append("\n" + ctx.t("**Output:** {output}", output=ctx.t("not recorded")))
        team_blocks.append("\n".join(lines))

    team_assignments_body = "\n\n".join(team_blocks) if team_blocks else f"- {ctx.t('None')}"

    # 4. Dependencies and sequencing
    dep_rows = []
    for p in goals:
        deps = p.get("depends_on")
        blks = p.get("blocks")
        has_deps = bool(deps if isinstance(deps, (list, tuple)) else (deps and str(deps).strip()))
        has_blks = bool(blks if isinstance(blks, (list, tuple)) else (blks and str(blks).strip()))
        if has_deps or has_blks:
            dep_str = format_id_list(deps, ctx.i18n)
            blk_str = format_id_list(blks, ctx.i18n)
            pid = p.get("id") or ctx.t("not set")
            dep_rows.append([pid, dep_str, blk_str])
    dep_table = ctx.md_table(["Goal", "Depends on", "Blocks"], dep_rows).strip()

    # 5. Milestones
    milestones = sorted(ctx.data.get("milestones", []), key=lambda m: id_number(m.get("id")))
    ms_rows = []
    for m in milestones:
        mid = m.get("id") or ctx.t("not set")
        m_title = m.get("title") or ctx.t("not recorded")
        m_due = str(m.get("due")) if m.get("due") else ctx.t("not set")
        m_status = ctx.enum("task_status", m.get("status"), "not recorded")
        ms_rows.append([mid, m_title, m_due, m_status])
    ms_table = ctx.md_table(["ID", "Milestone", "Due", "Status"], ms_rows).strip()

    # 6. Risks
    risks_closed = pc.statuses(ctx.cfg, "risks", "closed")
    all_risks = sorted(ctx.data.get("risks", []), key=lambda r: id_number(r.get("id")))
    risk_rows = []
    for r in all_risks:
        if r.get("status") in risks_closed:
            continue
        rid = r.get("id") or ctx.t("not set")
        rtitle = r.get("title") or ctx.t("not recorded")
        prob = ctx.enum("risk_level", r.get("probability"), "not set")
        impact = ctx.enum("risk_level", r.get("impact"), "not set")
        owner = ctx.person(r.get("owner"))
        mit = r.get("mitigation") or ctx.t("not recorded")
        risk_rows.append([rid, rtitle, prob, impact, owner, mit])
    risks_table = ctx.md_table(["ID", "Risk", "Probability", "Impact", "Owner", "Mitigation"], risk_rows).strip()

    # 7. Assumptions
    assumptions = sorted(ctx.data.get("assumptions", []), key=lambda a: id_number(a.get("id")))
    asm_lines = []
    for a in assumptions:
        txt = a.get("text") or ctx.t("not recorded")
        aid = a.get("id", "")
        asm_lines.append(f"- {pc.inline(txt)} `{aid}`")
    assumptions_body = "\n".join(asm_lines) if asm_lines else f"- {ctx.t('None')}"

    # 8. Change log
    changes_accepted = pc.statuses(ctx.cfg, "changes", "accepted")
    all_changes = sorted(ctx.data.get("changes", []), key=lambda c: id_number(c.get("id")))
    change_rows = []
    for c in all_changes:
        if c.get("status") not in changes_accepted:
            continue
        c_date = str(c.get("decided_on") or c.get("date") or ctx.t("not set"))
        c_change = c.get("title") or ctx.t("not recorded")
        c_decided_by = ctx.person(c.get("decided_by"))
        change_rows.append([c_date, c_change, c_decided_by])
    change_log_table = ctx.md_table(["Date", "Change", "Decided by"], change_rows).strip()

    # Notes
    missing_due = sum(1 for t in open_tasks if not t.get("due"))
    notes = []
    if missing_due:
        notes.append(f"{missing_due} open tasks have no due date")

    return Filled(
        values={},
        sections={
            "Team": team_body,
            "Goals": goals_body,
            "Team assignments": team_assignments_body,
            "Dependencies and sequencing": dep_table,
            "Milestones": ms_table,
            "Risks": risks_table,
            "Assumptions": assumptions_body,
            "Change log": change_log_table,
        },
        slots={},
        notes=notes,
    )


def _wbs_key(val):
    if isinstance(val, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", val):
        return tuple(int(p) for p in val.split("."))
    return None


def _group_wbs(group_tasks):
    codes = [t["wbs"] for t in group_tasks if _wbs_key(t.get("wbs")) is not None]
    if not codes:
        return None
    if len(codes) == 1:
        return codes[0]
    parts = [c.split(".") for c in codes]
    prefix = []
    for col in zip(*parts):
        if len(set(col)) == 1:
            prefix.append(col[0])
        else:
            break
    return ".".join(prefix) if prefix else min(codes, key=_wbs_key)


def _wbs_tree(goals, tasks, names, i18n=None):
    """(tree lines, dictionary rows, notes) from the kept goals and tasks (dropped ones already left out).
    A number is its id-order position unless the entry has a typed `wbs`, which wins; a computed number skips numbers a typed wbs already holds.
    Siblings are listed in final-number order. A child of a dropped parent moves up to its goal."""
    t_str = i18n.t if i18n is not None else (lambda s: s)
    pools = {"g": {g["id"]: g for g in goals if isinstance(g.get("id"), str)}, "t": {t["id"]: t for t in tasks if isinstance(t.get("id"), str)}}

    def parent_of(kind, e):
        pool, pid = pools[kind], e.get("parent")
        p = pool.get(pid) if isinstance(pid, str) else None
        q, seen = p, {e["id"]}
        while q is not None and q["id"] not in seen:  # a parent cycle (render_views reports it): the entry becomes a root
            seen.add(q["id"])
            q = pool.get(q.get("parent")) if isinstance(q.get("parent"), str) else None
        return None if q is not None else p

    children = {}
    for kind, pool in (("g", pools["g"]), ("t", pools["t"])):  # goals first, so under a goal its goals come before its tasks
        for e in sorted(pool.values(), key=lambda e: id_number(e["id"])):
            p = parent_of(kind, e)
            goal = e.get("goal") if kind == "t" else None
            key = (kind, p["id"]) if p else ("g", goal) if isinstance(goal, str) and goal in pools["g"] else "root" if kind == "g" else "nogoal"
            children.setdefault(key, []).append((kind, e))

    typed = lambda e: e["wbs"] if _wbs_key(e.get("wbs")) is not None else None
    taken = {typed(e) for k in "gt" for e in pools[k].values()} - {None}
    lines, rows, notes = [], [], []

    def walk(items, prefix, depth):
        numbered = []
        for pos, (kind, e) in enumerate(items, 1):
            num = typed(e)
            if num is None:
                while f"{prefix}{pos}" in taken:
                    pos += 1
                num = f"{prefix}{pos}"
                taken.add(num)
            elif prefix and not num.startswith(prefix):
                notes.append(f"WBS tree: {e['id']} has wbs {num}, which does not start with its parent's number {prefix[:-1]}")
            numbered.append((num, kind, e))
        for num, kind, e in sorted(numbered, key=lambda x: _wbs_key(x[0])):  # final-number order; a tie keeps id order
            if kind == "n":
                lines.append(f"{'  ' * depth}- {num} {t_str('No goal')}")
                walk(children["nogoal"], num + ".", depth + 1)
                continue
            lines.append(f"{'  ' * depth}- {num} {pc.inline(e.get('title') or t_str('not recorded'))} ({e['id']})")
            if kind == "g":
                val = lambda v: v if v not in (None, "", []) else t_str("not set")
                rows.append([num, val(e.get("title")), val(e.get("output")), val(e.get("acceptance")), pc.person(e.get("owner"), names, i18n=i18n)])
            walk(children.get((kind, e["id"]), []), num + ".", depth + 1)

    walk(children.get("root", []) + ([("n", {})] if children.get("nogoal") else []), "", 0)
    return lines, rows, notes


@generator("scope-wbs")
def generate_scope_wbs(ctx: Ctx) -> Filled:
    task_dropped = set(pc.statuses(ctx.cfg, "tasks", "closed")) - set(pc.statuses(ctx.cfg, "tasks", "done"))
    tasks = sorted(
        (t for t in ctx.data.get("tasks", []) if t.get("status") not in task_dropped),
        key=lambda t: (_wbs_key(t.get("wbs")) is None, _wbs_key(t.get("wbs")) or (), id_number(t.get("id"))),
    )
    reqs_of_task = {}
    for r in ctx.data.get("requirements", []):
        rt = r.get("related_tasks") or []
        for tid in rt if isinstance(rt, list) else [rt]:
            reqs_of_task.setdefault(tid, []).append(r.get("id"))

    groups = {}
    for t in tasks:
        groups.setdefault(str(t.get("group") or "no group"), []).append(t)

    group_wbs_map = {g: _group_wbs(ts) for g, ts in groups.items()}
    ordered_groups = sorted(
        groups,
        key=lambda g: (group_wbs_map[g] is None, _wbs_key(group_wbs_map[g]) or (), g == "no group", g),
    )

    rows = []
    for g in ordered_groups:
        ts = groups[g]
        owners = list(dict.fromkeys(ctx.person(t.get("owner")) for t in ts if t.get("owner")))
        ids = list(dict.fromkeys([t.get("id") for t in ts] + [r for t in ts for r in reqs_of_task.get(t.get("id"), [])]))
        parts = [
            f"{t['wbs']} {pc.inline(t.get('title') or ctx.t('not recorded'))}" if _wbs_key(t.get("wbs")) is not None
            else pc.inline(t.get("title") or ctx.t("not recorded"))
            for t in ts
        ]
        g_label = ctx.t("no group") if g == "no group" else g
        rows.append([group_wbs_map[g] or ctx.t("not set"), g_label, "; ".join(parts),
                     ", ".join(owners) or ctx.t("not set"), ctx.t("not set"), code_list(ids, ctx.i18n)])

    goal_dropped = set(pc.statuses(ctx.cfg, "goals", "closed")) - set(pc.statuses(ctx.cfg, "tasks", "done"))  # goals use the task statuses
    tree, dictionary, tree_notes = _wbs_tree([g for g in ctx.data.get("goals", []) if g.get("status") not in goal_dropped], tasks, ctx.names, i18n=ctx.i18n)

    accepted = set(pc.statuses(ctx.cfg, "changes", "accepted"))
    agreed_changes = sorted(
        (c for c in ctx.data.get("changes", []) if c.get("status") in accepted),
        key=lambda c: (str(c.get("decided_on") or c.get("date") or ""), id_number(c.get("id"))),
    )
    change_rows = [
        [
            c.get("id") or ctx.t("not set"),
            c.get("title") or ctx.t("not recorded"),
            ctx.enum("change_status", c.get("status"), "not set"),
            c.get("decided_on") or c.get("date") or ctx.t("not set"),
            c.get("impact") or ctx.t("not recorded"),
        ]
        for c in agreed_changes
    ]

    notes = ["Work breakdown: the Milestone column is not set because tasks carry no milestone link"] if rows else []
    notes += tree_notes
    if no_owner := sum(1 for t in tasks if not t.get("owner")):
        notes.append(f"{no_owner} tasks have no owner")

    return Filled(
        values={},
        sections={
            "Work breakdown": ctx.md_table(["WBS", "Deliverable", "Parts", "Owner", "Milestone", "Tasks and requirements"], rows).strip(),
            "WBS tree": "\n".join(tree) or f"- {ctx.t('None')}",
            "WBS dictionary": ctx.md_table(["WBS", "Deliverable", "Description", "Acceptance", "Owner"], dictionary).strip(),
            "Scope changes": ctx.md_table(["ID", "Change", "Status", "Date", "Impact"], change_rows).strip(),
        },
        slots={},
        notes=notes,
        optional={"WBS tree", "WBS dictionary", "Scope changes"},  # added in template_version 2/3; an older override still generates
    )


@generator("work-order")
def generate_work_order(ctx: Ctx) -> Filled:
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    open_tasks = [t for t in ctx.data.get("tasks", []) if t.get("status") not in task_closed]
    notes = []
    if ctx.tasks:
        notes += [f"task {t.get('id')} is {t.get('status')}, so it is left out" for t in ctx.data.get("tasks", []) if t.get("id") in ctx.tasks and t not in open_tasks]
        open_tasks = [t for t in open_tasks if t.get("id") in ctx.tasks]
    by_person = {}
    unset = ctx.t("not set")
    for t in open_tasks:
        by_person.setdefault(ctx.person(t.get("owner")), []).append(t)

    roster_order = [ctx.person(r.get("slug")) for r in ctx.data.get("roster", [])]
    order = [p for p in roster_order if p in by_person]
    order += sorted(p for p in by_person if p not in order and p != unset) + ([unset] if unset in by_person else [])

    prio_list = ctx.cfg.get("vocab", {}).get("priority_order") or []
    prio_rank = {p: i for i, p in enumerate(prio_list)}

    def task_key(t):
        p = prio_rank.get(t.get("priority"), len(prio_list))
        d = str(t.get("due") or "")
        return (p, not d, d, id_number(t.get("id")))

    # one table (structure_check wants a table directly under `## Tasks`), grouped by person
    rows = [[f"{t.get('title') or ctx.t('not recorded')} `{t.get('id', '')}`", p, str(t.get("due")) if t.get("due") else unset]
            for p in order for t in sorted(by_person[p], key=task_key)]

    dues = [str(t["due"]) for t in open_tasks if t.get("due")]
    if missing_due := sum(1 for t in open_tasks if not t.get("due")):
        notes.append(f"{missing_due} open tasks have no due date")

    return Filled(
        values={"lead": pc.inline(", ".join(order)) or unset, "due date": max(dues) if dues else unset},
        sections={"Tasks": ctx.md_table(["Task", "Owner", "Due"], rows).strip()},
        slots={},
        notes=notes,
    )


@generator("stage-plan")
def generate_stage_plan(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    months = _window_months(w_start, w_end)
    month_set = set(months)

    if ctx.milestone:
        end_ms = next((m for m in ctx.data.get("milestones", []) if m.get("id") == ctx.milestone), None)
        ms_title = pc.inline(end_ms.get("title") or ctx.t("not recorded")) if end_ms else ctx.t("not recorded")
        end_ms_label = f"`{ctx.milestone}` {ms_title}"
    else:
        end_ms_label = ctx.t("not set")

    # 1. Milestones due in window
    stage_milestones = []
    for m in ctx.data.get("milestones", []):
        d = pc.to_date(m.get("due"))
        if d is not None and w_start <= d <= w_end:
            stage_milestones.append((d, id_number(m.get("id")), m))
    stage_milestones.sort(key=lambda x: (x[0], x[1]))
    ms_entries = [x[2] for x in stage_milestones]

    ms_rows = [
        [
            f"`{m.get('id')}`" if m.get("id") else ctx.t("not set"),
            m.get("title") or ctx.t("not recorded"),
            str(m.get("start")) if m.get("start") else ctx.t("not set"),
            str(m.get("due")) if m.get("due") else ctx.t("not set"),
            ctx.person(m.get("owner")),
            m.get("exit_criteria") or ctx.t("not set"),
            ctx.enum("task_status", m.get("status"), "not recorded"),
        ]
        for m in ms_entries
    ]

    # 2. Open tasks due in window; undated ones and those due before it become a note:
    task_closed = set(pc.statuses(ctx.cfg, "tasks", "closed"))
    prio_list = ctx.cfg.get("vocab", {}).get("priority_order") or []
    prio_rank = {p: i for i, p in enumerate(prio_list)}

    stage_tasks = []
    undated_open = []
    earlier_open = []
    for t in ctx.data.get("tasks", []):
        if t.get("status") in task_closed:
            continue
        d = pc.to_date(t.get("due"))
        if d is None:
            undated_open.append(t)
        elif d < w_start:
            earlier_open.append(t)
        elif w_start <= d <= w_end:
            stage_tasks.append((d, prio_rank.get(t.get("priority"), len(prio_list)), id_number(t.get("id")), t))

    stage_tasks.sort(key=lambda x: (x[0], x[1], x[2]))
    task_entries = [x[3] for x in stage_tasks]

    task_rows = [
        [
            f"`{t.get('id')}`" if t.get("id") else ctx.t("not set"),
            t.get("title") or ctx.t("not recorded"),
            format_id_list(t.get("goal"), ctx.i18n),
            ctx.person(t.get("owner")),
            str(t.get("start")) if t.get("start") else ctx.t("not set"),
            str(t.get("due")) if t.get("due") else ctx.t("not set"),
            ctx.enum("priority_order", t.get("priority"), "not set"),
            ctx.enum("task_status", t.get("status"), "not recorded"),
        ]
        for t in task_entries
    ]

    notes = []
    for left_out, why in ((undated_open, "have no due date"), (earlier_open, "are due before the stage starts and are not in its tables")):
        if left_out:
            left_out.sort(key=lambda t: id_number(t.get("id")))
            count = len(left_out)
            sample = [str(t.get("id")) for t in left_out[:10]]
            more = f", and {count - 10} more" if count > 10 else ""
            notes.append(f"{count} open tasks {why}: {', '.join(sample)}{more}")

    # 3. Goals pointed to by stage open tasks (deliverables)
    goal_ids = set()
    for t in task_entries:
        g = t.get("goal")
        for gid in (g if isinstance(g, list) else [g]):
            if gid:
                goal_ids.add(gid)

    stage_goals = sorted(
        (g for g in ctx.data.get("goals", []) if g.get("id") in goal_ids),
        key=lambda g: id_number(g.get("id")),
    )
    goal_rows = [
        [
            f"`{g.get('id')}`" if g.get("id") else ctx.t("not set"),
            g.get("title") or ctx.t("not recorded"),
            g.get("output") or ctx.t("not recorded"),
            g.get("acceptance") or ctx.t("not set"),
            ctx.person(g.get("owner")),
            str(g.get("due")) if g.get("due") else ctx.t("not set"),
        ]
        for g in stage_goals
    ]

    # 4. Owners of stage milestones and open tasks, and their capacity for the window's months
    roster_entries = ctx.data.get("roster", [])
    roster_roles = {r.get("slug"): r.get("role") for r in roster_entries if isinstance(r, dict) and r.get("slug")}
    roster_order = [r.get("slug") for r in roster_entries if isinstance(r, dict) and r.get("slug")]

    stage_owner_set = set()
    for entry in (*ms_entries, *task_entries):
        for slug in _owner_slugs(entry.get("owner")):
            stage_owner_set.add(slug)

    ordered_owners = [s for s in roster_order if s in stage_owner_set]
    ordered_owners += sorted(s for s in stage_owner_set if s not in set(roster_order))

    cap_lookup = {}
    for c in ctx.data.get("capacity", []):
        cp = c.get("period")
        who = c.get("person")
        if cp and who:
            cap_lookup[(str(who).strip(), str(cp).strip())] = c

    cap_rows = []
    for slug in ordered_owners:
        person_name = ctx.person(slug)
        role = roster_roles.get(slug) or ctx.t("not set")
        for month in months:
            cap = cap_lookup.get((slug, month))
            wd = cap.get("working_days") if cap else None
            ld = cap.get("leave_days") if cap else None
            has_wd = pc.is_number(wd)
            has_ld = pc.is_number(ld)
            wd_str = ctx.fmt_amount(wd) if has_wd else ctx.t("not provided")
            ld_str = ctx.fmt_amount(ld) if has_ld else ctx.t("not provided")
            avail_str = ctx.fmt_amount(wd - ld) if (has_wd and has_ld) else ctx.t("not provided")
            open_count = sum(
                1 for d, _, _, t in stage_tasks
                if d.strftime("%Y-%m") == month and slug in _owner_slugs(t.get("owner"))
            )
            cap_rows.append([person_name, role, month, wd_str, ld_str, avail_str, ctx.num(open_count)])

    # 5. Budget lines whose period month overlaps the window
    currency = (ctx.cfg.get("project") or {}).get("currency")
    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    stage_budget = sorted(
        (
            b for b in ctx.data.get("budget", [])
            if b.get("status") not in budget_closed and b.get("period") in month_set
        ),
        key=lambda b: (str(b.get("period") or ""), id_number(b.get("id"))),
    )
    budget_rows = []
    for b in stage_budget:
        _, appr, act, comm, forecast, _ = _budget_amounts(b, ctx.cfg)
        amt = lambda v: ctx.fmt_amount(v) if v is not None else ctx.t("not provided")  # noqa: E731
        budget_rows.append([
            f"`{b.get('id')}`" if b.get("id") else ctx.t("not set"),
            b.get("item") or ctx.t("not recorded"),
            ctx.enum("budget_category", b.get("category"), "not set"),
            str(b.get("period")),
            amt(appr),
            amt(act),
            amt(comm),
            amt(forecast),
        ])
    budget_body = (ctx.t("Amounts in {currency}.", currency=currency) + "\n\n" if currency else "") + ctx.md_table(
        ["ID", "Item", "Category", "Period", "Approved", "Actual", "Committed", "Forecast"],
        budget_rows,
    ).strip()

    # 6. Tests linked by tests.task or tasks.tests to stage open tasks
    stage_task_ids = {t.get("id") for t in task_entries if t.get("id")}
    test_rows = []
    for tst in sorted(ctx.data.get("tests", []), key=lambda x: id_number(x.get("id"))):
        raw_task = tst.get("task")
        linked = [str(x) for x in (raw_task if isinstance(raw_task, list) else [raw_task]) if x]
        for t in task_entries:
            named = t.get("tests")
            if tst.get("id") in (named if isinstance(named, list) else [named]) and str(t.get("id")) not in linked:
                linked.append(str(t.get("id")))
        matched = [tid for tid in linked if tid in stage_task_ids]
        if matched:
            test_rows.append([
                f"`{tst.get('id')}`" if tst.get("id") else ctx.t("not set"),
                tst.get("title") or ctx.t("not recorded"),
                format_id_list(matched, ctx.i18n),
                ctx.enum("test_kind", tst.get("kind"), "not set"),
                ctx.enum("test_status", tst.get("status"), "not recorded"),
                ctx.person(tst.get("owner")),
            ])

    return Filled(
        values={
            "start": str(w_start),
            "end": str(w_end),
            "milestone": end_ms_label,
        },
        sections={
            "Deliverables": ctx.md_table(["ID", "Deliverable", "Output", "Acceptance", "Owner", "Due"], goal_rows).strip(),
            "Milestones": ctx.md_table(["ID", "Milestone", "Start", "Due", "Owner", "Exit criteria", "Status"], ms_rows).strip(),
            "Tasks": ctx.md_table(["ID", "Task", "Goal", "Owner", "Start", "Due", "Priority", "Status"], task_rows).strip(),
            "Team and capacity": ctx.md_table(["Person", "Role", "Month", "Working days", "Leave", "Available days", "Open tasks"], cap_rows).strip(),
            "Budget": budget_body,
            "Tests": ctx.md_table(["ID", "Test", "Task", "Kind", "Status", "Owner"], test_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("capacity-plan")
def generate_capacity_plan(ctx: Ctx) -> Filled:
    month = majority_month(ctx.window)
    open_tasks = _open_entries(ctx, "tasks")
    cap = {(str(c.get("person")).strip(), str(c.get("period")).strip()): c for c in ctx.data.get("capacity", []) if c.get("person") and c.get("period")}
    per = {}  # owner slug (None for unassigned) -> [open tasks, estimated days, tasks with an estimate]
    shared = []
    for t in open_tasks:
        owners = _owner_slugs(t.get("owner")) or [None]
        if len(owners) > 1 and pc.is_number(t.get("estimate_days")):
            shared.append(str(t.get("id")))
        for o in owners:
            row = per.setdefault(o, [0, 0, 0])
            row[0] += 1
            if pc.is_number(t.get("estimate_days")):
                row[1] += t["estimate_days"]
                row[2] += 1
    roster_order = [r.get("slug") for r in ctx.data.get("roster", []) if isinstance(r, dict) and r.get("slug")]
    people = {s for (s, m) in cap if m == month} | {o for o in per if o is not None}
    ordered = [s for s in roster_order if s in people] + sorted(s for s in people if s not in set(roster_order))
    if None in per:
        ordered.append(None)
    rows, notes = [], []
    for slug in ordered:
        c = cap.get((slug, month)) or {}
        wd, ld = c.get("working_days"), c.get("leave_days")
        avail = wd - ld if pc.is_number(wd) and pc.is_number(ld) else None
        n_open, est, n_est = per.get(slug, [0, 0, 0])
        who = ctx.t("unassigned") if slug is None else ctx.person(slug)
        if n_est < n_open:
            notes.append(f"{who}: {n_open - n_est} of {n_open} open tasks have no `estimate_days`")
        pos = avail is not None and avail > 0
        rows.append([
            who,
            ctx.fmt_amount(wd) if pc.is_number(wd) else ctx.t("not provided"),
            ctx.fmt_amount(ld) if pc.is_number(ld) else ctx.t("not provided"),
            ctx.fmt_amount(avail) if avail is not None else ctx.t("not provided"),
            ctx.num(n_open),
            ctx.fmt_amount(est) if n_est else ctx.t("not provided"),
            ctx.fmt_amount(n_open / avail) if pos else ctx.t("not provided"),
            f"{ctx.num(round(100 * est / avail))}%" if pos and n_est else ctx.t("not provided"),
        ])
    if shared:
        notes.append(f"tasks with several owners count in full for each owner: {', '.join(sorted(shared, key=id_number))}")
    return Filled(
        values={},
        sections={"Capacity by person": ctx.md_table(["Person", "Working days", "Leave", "Available days", "Open tasks", "Estimated days", "Tasks per available day", "Load"], rows).strip()},
        slots={},
        notes=notes,
    )


@generator("go-live-plan")
def generate_go_live_plan(ctx: Ctx) -> Filled:
    notes = []

    # 1. Environments
    env_rows = []
    for e in sorted(ctx.data.get("environments", []), key=lambda x: id_number(x.get("id"))):
        env_rows.append([
            f"`{e.get('id')}`" if e.get("id") else ctx.t("not set"),
            e.get("name") or ctx.t("not recorded"),
            ctx.enum("environment_kind", e.get("kind"), "not set"),
            e.get("location") or ctx.t("not recorded"),
            e.get("deploy") or ctx.t("not recorded"),
            ctx.person(e.get("owner")),
            ctx.enum("environment_status", e.get("status"), "not recorded"),
        ])

    # 2. Milestones
    ms_rows = []
    for m in sorted(ctx.data.get("milestones", []), key=lambda x: (not x.get("due"), str(x.get("due") or ""), id_number(x.get("id")))):
        ms_rows.append([
            f"`{m.get('id')}`" if m.get("id") else ctx.t("not set"),
            m.get("title") or ctx.t("not recorded"),
            str(m.get("due")) if m.get("due") else ctx.t("not set"),
            ctx.person(m.get("owner")),
            ctx.enum("task_status", m.get("status"), "not recorded"),
            m.get("exit_criteria") or ctx.t("not recorded"),
        ])

    # 3. Open and blocking tasks (blocked first, then priority, due, id)
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    task_blocked = pc.statuses(ctx.cfg, "tasks", "blocked")
    sort_key = task_sort_key_for(ctx.cfg)
    open_tasks = [t for t in ctx.data.get("tasks", []) if t.get("status") not in task_closed]
    open_tasks.sort(key=lambda t: (t.get("status") not in task_blocked, sort_key(t)))
    blocked_ids = [str(t.get("id")) for t in open_tasks if t.get("status") in task_blocked and t.get("id")]
    if blocked_ids:
        notes.append(f"{len(blocked_ids)} blocked open tasks: {', '.join(blocked_ids)}")
    task_rows = []
    for t in open_tasks:
        deps = []
        for field in ("depends_on", "dependency"):
            val = t.get(field)
            if isinstance(val, list):
                deps.extend(str(x) for x in val if x)
            elif val:
                deps.append(str(val))
        task_rows.append([
            f"`{t.get('id')}`" if t.get("id") else ctx.t("not set"),
            t.get("title") or ctx.t("not recorded"),
            ctx.person(t.get("owner")),
            ctx.enum("priority_order", t.get("priority"), "not set"),
            str(t.get("due")) if t.get("due") else ctx.t("not set"),
            ctx.enum("task_status", t.get("status"), "not recorded"),
            format_id_list(deps, ctx.i18n),
        ])

    # 4. Smoke and acceptance tests
    smoke_kinds = ("smoke", "acceptance")
    tests_sorted = sorted(
        (tst for tst in ctx.data.get("tests", []) if tst.get("kind") in smoke_kinds),
        key=lambda x: (0 if x.get("kind") == "smoke" else 1, id_number(x.get("id"))),
    )
    not_passed = [str(tst.get("id")) for tst in tests_sorted if tst.get("status") != "passed" and tst.get("id")]
    if not_passed:
        notes.append(f"{len(not_passed)} smoke or acceptance tests are not passed: {', '.join(not_passed)}")
    test_rows = []
    for tst in tests_sorted:
        test_rows.append([
            f"`{tst.get('id')}`" if tst.get("id") else ctx.t("not set"),
            tst.get("title") or ctx.t("not recorded"),
            ctx.enum("test_kind", tst.get("kind"), "not set"),
            tst.get("expected") or ctx.t("not recorded"),
            ctx.person(tst.get("owner")),
            ctx.enum("test_status", tst.get("status"), "not recorded"),
        ])

    return Filled(
        values={},
        sections={
            "Environments": ctx.md_table(["ID", "Name", "Kind", "Location", "Deploy", "Owner", "Status"], env_rows).strip(),
            "Milestones": ctx.md_table(["ID", "Milestone", "Due", "Owner", "Status", "Exit criteria"], ms_rows).strip(),
            "Open and blocking tasks": ctx.md_table(["ID", "Task", "Owner", "Priority", "Due", "Status", "Depends on"], task_rows).strip(),
            "Smoke verification steps": ctx.md_table(["ID", "Test", "Kind", "Expected", "Owner", "Status"], test_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("weekly-plan")
def generate_weekly_plan(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    month = majority_month(ctx.window)
    sort_key = task_sort_key_for(ctx.cfg)
    waiting = waiting_on_map(ctx)
    open_tasks = _open_entries(ctx, "tasks")

    # Plan by person: open tasks in progress, due on or before week end (including overdue), or undated in this month
    week_tasks = []
    carried = []
    for t in open_tasks:
        d = pc.to_date(t.get("due"))
        if d is not None and d < w_start:
            carried.append(t)
            week_tasks.append(t)
        elif t.get("status") == "in-progress" or (d is not None and d <= w_end) or (d is None and t.get("period") == month):
            week_tasks.append(t)

    cap_lookup = {}
    for c in ctx.data.get("capacity", []):
        if c.get("person") and c.get("period"):
            cap_lookup[(str(c.get("person")).strip(), str(c.get("period")).strip())] = c

    by_person: dict[str | None, list[dict]] = {}
    for t in week_tasks:
        owners = _owner_slugs(t.get("owner")) or [None]
        for slug in owners:
            by_person.setdefault(slug, []).append(t)

    roster_order = [r.get("slug") for r in ctx.data.get("roster", []) if isinstance(r, dict) and r.get("slug")]
    ordered_owners = [s for s in roster_order if s in by_person]
    ordered_owners += sorted(s for s in by_person if s is not None and s not in set(roster_order))
    if None in by_person:
        ordered_owners.append(None)

    person_blocks = []
    for slug in ordered_owners:
        who = ctx.t("unassigned") if slug is None else ctx.person(slug)
        cap = cap_lookup.get((slug, month)) if slug is not None else None
        wd = cap.get("working_days") if cap else None
        ld = cap.get("leave_days") if cap else None
        if pc.is_number(wd) and pc.is_number(ld):
            heading = ctx.t("{name} - capacity {days} days", name=pc.inline(who), days=ctx.fmt_amount(wd - ld))
        else:
            heading = ctx.t("{name} - capacity {days}", name=pc.inline(who), days=ctx.t("not provided"))
        rows = []
        for t in sorted(by_person[slug], key=sort_key):
            tid = t.get("id", "")
            waits = waiting.get(tid) or []
            raw_note = str(t.get("notes") or "").strip()
            blk = ctx.t("blocked by {ids}", ids=format_id_list(waits, ctx.i18n)) if waits else ""
            if raw_note and blk:
                note_cell = f"{raw_note}; {blk}"
            elif blk:
                note_cell = blk
            elif raw_note:
                note_cell = raw_note
            else:
                note_cell = ctx.t("not recorded")
            rows.append([
                _id_cell(t, ctx),
                t.get("title") or ctx.t("not recorded"),
                ctx.enum("priority_order", t.get("priority"), "not set"),
                str(t.get("due")) if t.get("due") else ctx.t("not set"),
                note_cell,
            ])
        table = ctx.md_table(["ID", "Task", "Priority", "Due", "Notes"], rows).strip()
        person_blocks.append(f"### {heading}\n\n{table}")

    plan_body = "\n\n".join(person_blocks) if person_blocks else f"- {ctx.t('None')}"

    carried_lines = []
    for t in sorted(carried, key=sort_key):
        tid = t.get("id", "")
        title = t.get("title") or ctx.t("not recorded")
        waits = waiting.get(tid) or []
        due_str = str(t.get("due")) if t.get("due") else ctx.t("not set")
        if waits:
            blk = ctx.t("blocked by {ids}", ids=format_id_list(waits, ctx.i18n))
            carried_lines.append(f"- {pc.inline(title)} `{tid}` - {due_str} ({blk})")
        else:
            carried_lines.append(f"- {pc.inline(title)} `{tid}` - {due_str}")
    carried_body = "\n".join(carried_lines) if carried_lines else f"- {ctx.t('None')}"

    action_rows = []
    for a in sorted(
        (a for a in _open_entries(ctx, "actions") if (d := pc.to_date(a.get("due"))) is not None and d <= w_end),
        key=lambda a: (str(a.get("due") or ""), id_number(a.get("id"))),
    ):
        action_rows.append([
            _id_cell(a, ctx),
            a.get("text") or ctx.t("not recorded"),
            ctx.person(a.get("owner")),
            str(a.get("due")) if a.get("due") else ctx.t("not set"),
        ])

    return Filled(
        values={"first day": str(w_start), "last day": str(w_end)},
        sections={
            "Plan by person": plan_body,
            "Carried over from last week": carried_body,
            "Actions due": ctx.md_table(["ID", "Action", "Owner", "Due"], action_rows).strip(),
        },
        slots={},
        notes=[],
    )


@generator("roadmap")
def generate_roadmap(ctx: Ctx) -> Filled:
    w_start, w_end = ctx.window
    month = majority_month(ctx.window)
    goal_closed = set(pc.statuses(ctx.cfg, "goals", "closed"))
    now_goals = []
    for g in ctx.data.get("goals", []):
        d = pc.to_date(g.get("due"))
        if g.get("period"):
            if g.get("period") == month:
                now_goals.append(g)
        elif (d is not None and w_start <= d <= w_end) or g.get("status") not in goal_closed:
            now_goals.append(g)
    now_goals.sort(key=lambda g: (not g.get("due"), str(g.get("due") or ""), id_number(g.get("id"))))
    now_rows = [
        [
            _id_cell(g, ctx),
            g.get("title") or ctx.t("not recorded"),
            ctx.person(g.get("owner")),
            str(g.get("due")) if g.get("due") else ctx.t("not set"),
            ctx.enum("task_status", g.get("status"), "not recorded"),
        ]
        for g in now_goals
    ]

    milestones = sorted(
        ctx.data.get("milestones", []),
        key=lambda m: (not m.get("due"), str(m.get("due") or ""), id_number(m.get("id"))),
    )
    notes = []
    ms_rows = []
    for m in milestones:
        mid = m.get("id")
        if not m.get("owner"):
            notes.append(f"milestone {mid} has no owner")
        if not m.get("due"):
            notes.append(f"milestone {mid} has no due date")
        if not m.get("exit_criteria"):
            notes.append(f"milestone {mid} has no exit criteria")
        ms_rows.append([
            _id_cell(m, ctx),
            m.get("title") or ctx.t("not recorded"),
            ctx.person(m.get("owner")),
            str(m.get("due")) if m.get("due") else ctx.t("not set"),
            m.get("exit_criteria") or ctx.t("not set"),
            format_id_list(m.get("depends_on"), ctx.i18n),
            ctx.enum("task_status", m.get("status"), "not recorded"),
        ])

    return Filled(
        values={},
        sections={
            "Now ({{period}})": ctx.md_table(["ID", "Item", "Owner", "Target", "Status"], now_rows).strip(),
            "Milestones": ctx.md_table(["ID", "Milestone", "Owner", "Due", "Exit criteria", "Depends on", "Status"], ms_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("quality-plan")
def generate_quality_plan(ctx: Ctx) -> Filled:
    tests = ctx.data.get("tests", [])
    kind_order = ctx.cfg.get("vocab", {}).get("test_kind") or []
    counts: dict[str, list[int]] = {}
    for tst in tests:
        k = str(tst.get("kind") or "").strip() or "not set"
        pair = counts.setdefault(k, [0, 0])
        pair[0] += 1
        if tst.get("status") == "failed":
            pair[1] += 1
    ordered_kinds = [k for k in kind_order if k in counts]
    ordered_kinds += sorted(k for k in counts if k not in ordered_kinds and k != "not set")
    if "not set" in counts:
        ordered_kinds.append("not set")
    level_rows = [
        [
            ctx.t("not set") if k == "not set" else ctx.enum("test_kind", k),
            ctx.num(counts[k][0]),
            ctx.num(counts[k][1]),
            "{{purpose}}",
        ]
        for k in ordered_kinds
    ]

    env_rows = []
    for e in sorted(ctx.data.get("environments", []), key=lambda x: id_number(x.get("id"))):
        eid = e.get("id")
        ename = pc.inline(e.get("name") or ctx.t("not recorded"))
        env_rows.append([
            f"`{eid}` {ename}" if eid else ename,
            ctx.enum("environment_kind", e.get("kind"), "not set"),
            e.get("notes") or ctx.t("not recorded"),
            ctx.person(e.get("owner")),
        ])

    goal_rows = []
    for g in sorted(ctx.data.get("goals", []), key=lambda x: id_number(x.get("id"))):
        goal_rows.append([
            _id_cell(g, ctx),
            g.get("title") or ctx.t("not recorded"),
            g.get("acceptance") or ctx.t("not set"),
            ctx.person(g.get("accepted_by")),
        ])

    tests_by_req: dict[str, list[str]] = {}
    for tst in sorted(tests, key=lambda x: id_number(x.get("id"))):
        req = tst.get("requirement")
        tid = tst.get("id")
        if not tid or not req:
            continue
        for rid in (req if isinstance(req, list) else [req]):
            if rid:
                tests_by_req.setdefault(str(rid), []).append(str(tid))

    notes = []
    req_rows = []
    untested = []
    for r in sorted(ctx.data.get("requirements", []), key=lambda x: id_number(x.get("id"))):
        rid = r.get("id")
        linked = tests_by_req.get(str(rid), []) if rid else []
        if not linked and rid:
            untested.append(str(rid))
        req_rows.append([
            _id_cell(r, ctx),
            r.get("title") or ctx.t("not recorded"),
            format_id_list(linked, ctx.i18n),
        ])
    if untested:
        notes.append(f"{len(untested)} requirements have no linked test: {', '.join(untested)}")

    return Filled(
        values={},
        sections={
            "Test levels": ctx.md_table(["Test kind", "Tests", "Failing", "Purpose"], level_rows).strip(),
            "Environments": ctx.md_table(["Environment", "Kind", "Used for", "Owner"], env_rows).strip(),
            "Deliverable acceptance criteria": ctx.md_table(["Goal", "Deliverable", "Acceptance", "Accepted by"], goal_rows).strip(),
            "Requirements and tests": ctx.md_table(["Requirement", "Title", "Tests"], req_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("project-charter")
def generate_project_charter(ctx: Ctx) -> Filled:
    goals_by_obj: dict[str, list[str]] = {}
    goals_dropped = set(pc.statuses(ctx.cfg, "goals", "closed")) - set(pc.statuses(ctx.cfg, "goals", "done") or pc.statuses(ctx.cfg, "tasks", "done"))
    goals = sorted((g for g in ctx.data.get("goals", []) if g.get("status") not in goals_dropped), key=lambda g: id_number(g.get("id")))
    for g in goals:
        gid = g.get("id")
        objs = g.get("objectives") or []
        for oid in (objs if isinstance(objs, list) else [objs]):
            if oid and gid:
                goals_by_obj.setdefault(str(oid), []).append(str(gid))

    obj_rows = []
    for o in sorted(ctx.data.get("objectives", []), key=lambda x: id_number(x.get("id"))):
        oid = o.get("id")
        title = pc.inline(o.get("title") or ctx.t("not recorded"))
        gids = goals_by_obj.get(str(oid), []) if oid else []
        measure = o.get("measure")
        target = o.get("target")
        if measure and target not in (None, ""):
            mt = f"{measure}: {target}"
        elif measure:
            mt = str(measure)
        elif target not in (None, ""):
            mt = str(target)
        else:
            mt = ctx.t("not recorded")
        obj_rows.append([
            f"`{oid}` {title}" if oid else title,
            format_id_list(gids, ctx.i18n) if gids else ctx.t("not set"),
            mt,
            str(o.get("due")) if o.get("due") else ctx.t("not set"),
        ])

    deliv_rows = [
        [
            g.get("output") or g.get("title") or ctx.t("not recorded"),
            ctx.person(g.get("owner")),
            _id_cell(g, ctx),
        ]
        for g in goals
    ]

    role_rows = [
        [
            r.get("role") or ctx.t("not set"),
            r.get("name") or r.get("slug") or ctx.t("not set"),
            "{{responsibility}}",
        ]
        for r in ctx.data.get("roster", [])
    ]

    asm_lines = [
        f"- {pc.inline(a.get('text') or ctx.t('not recorded'))} `{a.get('id', '')}`"
        for a in sorted(ctx.data.get("assumptions", []), key=lambda x: id_number(x.get("id")))
    ]
    asm_body = "\n".join(asm_lines) if asm_lines else f"- {ctx.t('None')}"

    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    proj_cur = (ctx.cfg.get("project") or {}).get("currency")
    budget_rows = []
    for b in sorted(ctx.data.get("budget", []), key=lambda x: id_number(x.get("id"))):
        if b.get("status") in budget_closed:
            continue
        cur = b.get("currency") or proj_cur
        cur_sfx = f" {cur}" if cur and b.get("currency") and b.get("currency") != proj_cur else ""
        amt = lambda v: (ctx.fmt_amount(v) + cur_sfx) if pc.is_number(v) else ctx.t("not provided")  # noqa: E731
        budget_rows.append([
            b.get("item") or ctx.t("not recorded"),
            amt(b.get("low")),
            amt(b.get("medium")),
            amt(b.get("high")),
            b.get("note") or ctx.t("not recorded"),
        ])
    cur_note = ctx.t("Amounts in {currency}.", currency=proj_cur) if proj_cur else ctx.t("currency not provided")
    budget_body = ctx.md_table(["Item", "Low", "Medium", "High", "Note"], budget_rows).strip() + "\n\n" + cur_note

    return Filled(
        values={},
        sections={
            "Objectives and success measures": ctx.md_table(["Objective", "Goal", "Measure of success", "Target date"], obj_rows).strip(),
            "Deliverables": ctx.md_table(["Deliverable", "Owner", "Goal"], deliv_rows).strip(),
            "Stakeholders and roles": ctx.md_table(["Role", "Name", "Responsibility"], role_rows).strip(),
            "Constraints and assumptions": asm_body,
            "Budget": budget_body,
        },
        slots={},
        notes=[],
    )


@generator("benefits-management-plan")
def generate_benefits_management_plan(ctx: Ctx) -> Filled:
    notes = []
    objectives = sorted(ctx.data.get("objectives", []), key=lambda x: id_number(x.get("id")))
    align_lines = []
    for o in objectives:
        oid = o.get("id")
        title = pc.inline(o.get("title") or ctx.t("not recorded"))
        measure = o.get("measure")
        target = o.get("target")
        detail = f" ({measure}: {target})" if measure and target not in (None, "") else ""
        align_lines.append(f"- `{oid}` {title}{detail}" if oid else f"- {title}{detail}")
    align_body = "\n".join(align_lines) if align_lines else f"- {ctx.t('not recorded')}"

    entries = sorted((b for b in ctx.data.get("benefits", []) if b.get("status") != "dropped"), key=lambda x: id_number(x.get("id")))
    pos = [b for b in entries if b.get("effect") != "disbenefit"]
    dis = [b for b in entries if b.get("effect") == "disbenefit"]

    ben_rows = []
    for b in pos:
        bid = b.get("id")
        if b.get("baseline") in (None, ""):
            notes.append(f"benefit {bid} has no baseline")
        if b.get("target") in (None, ""):
            notes.append(f"benefit {bid} has no target")
        if not b.get("metric"):
            notes.append(f"benefit {bid} has no metric")
        if not b.get("owner"):
            notes.append(f"benefit {bid} has no owner")
        ben_rows.append([
            _id_cell(b, ctx),
            b.get("title") or ctx.t("not recorded"),
            ctx.enum("benefit_kind", b.get("kind"), "not set"),
            b.get("metric") or ctx.t("not set"),
            str(b.get("baseline")) if b.get("baseline") not in (None, "") else ctx.t("not set"),
            str(b.get("target")) if b.get("target") not in (None, "") else ctx.t("not set"),
            ctx.person(b.get("owner")),
        ])

    sched_rows = [
        [
            _id_cell(b, ctx),
            str(b.get("review_date")) if b.get("review_date") else ctx.t("not set"),
            ctx.t("not set"),
            ctx.t("not set"),
        ]
        for b in entries
    ]

    asm_lines = []
    for a in sorted(ctx.data.get("assumptions", []), key=lambda x: id_number(x.get("id"))):
        aid = a.get("id")
        txt = pc.inline(a.get("text") or ctx.t("not recorded"))
        vb = f" ({a['validate_by']})" if a.get("validate_by") else ""
        asm_lines.append(f"- `{aid}` {txt}{vb}" if aid else f"- {txt}{vb}")
    asm_body = "\n".join(asm_lines) if asm_lines else f"- {ctx.t('not recorded')}"

    dis_lines = []
    for b in dis:
        bid = b.get("id")
        title = pc.inline(b.get("title") or ctx.t("not recorded"))
        metric = b.get("metric") or ctx.t("not set")
        base = b.get("baseline") if b.get("baseline") not in (None, "") else ctx.t("not set")
        tgt = b.get("target") if b.get("target") not in (None, "") else ctx.t("not set")
        owner = ctx.person(b.get("owner"))
        dis_lines.append(f"- `{bid}` {title} - {pc.inline(metric)} ({base} -> {tgt}, {pc.inline(owner)})")
    dis_body = "\n".join(dis_lines) if dis_lines else f"- {ctx.t('not recorded')}"

    risk_lines = []
    for r in _open_entries(ctx, "risks"):
        rid = r.get("id")
        title = pc.inline(r.get("title") or ctx.t("not recorded"))
        owner = ctx.person(r.get("owner"))
        mit = pc.inline(r.get("mitigation") or ctx.t("not recorded"))
        risk_lines.append(f"- `{rid}` {title} ({pc.inline(owner)}) - {mit}")
    risk_body = "\n".join(risk_lines) if risk_lines else f"- {ctx.t('not recorded')}"

    return Filled(
        values={},
        sections={
            "Strategic alignment": align_body,
            "Benefits": ctx.md_table(["ID", "Benefit", "Kind", "Metric", "Baseline", "Target", "Owner"], ben_rows).strip(),
            "Measurement and review schedule": ctx.md_table(["Benefit", "Review date", "Method", "Data source"], sched_rows).strip(),
            "Dependencies and assumptions": asm_body,
            "Dis-benefits": dis_body,
            "Risks to the benefits": risk_body,
        },
        slots={},
        notes=notes,
    )


@generator("statement-of-work")
def generate_statement_of_work(ctx: Ctx) -> Filled:
    v = next(e for e in ctx.data.get("vendors", []) if e.get("id") == ctx.entry)
    vendor_name = v.get("vendor") or v.get("item") or ctx.entry
    item = v.get("item") or ctx.t("not recorded")
    ref = v.get("contract_ref") or ctx.t("not recorded")

    purpose_line = ctx.t(
        "Statement of work for {vendor} (`{id}`, contract reference: {ref}); this document is not a legal contract.",
        vendor=pc.inline(vendor_name),
        id=ctx.entry,
        ref=pc.inline(ref),
    )

    notes = []
    sched_rows = []
    if v.get("start") or v.get("end") or v.get("renewal"):
        renewal = ctx.t("Renewal: {date}", date=str(v["renewal"])) if v.get("renewal") else ctx.t("not set")
        sched_rows.append([
            f"`{ctx.entry}` {pc.inline(item)}",
            str(v.get("start")) if v.get("start") else ctx.t("not set"),
            str(v.get("end")) if v.get("end") else ctx.t("not set"),
            renewal,
        ])
    notes.append(f"confirm which goals, requirements and milestones belong to vendor {ctx.entry}")

    proj_cur = (ctx.cfg.get("project") or {}).get("currency") or ""
    v_cur = v.get("currency") or proj_cur
    v_cur_sfx = f" {v_cur}" if v_cur else ""
    pay_lines = []
    if pc.is_number(v.get("value")):
        pay_lines.append("- " + ctx.t("Contract value: {value}", value=f"{ctx.fmt_amount(v['value'])}{v_cur_sfx}"))
    budget_closed = set(pc.statuses(ctx.cfg, "budget", "closed"))
    linked_budget = sorted(
        (b for b in ctx.data.get("budget", []) if b.get("vendor") == ctx.entry and b.get("status") not in budget_closed),
        key=lambda b: id_number(b.get("id")),
    )
    for b in linked_budget:
        bid = b.get("id")
        bitem = pc.inline(b.get("item") or ctx.t("not recorded"))
        bcur = b.get("currency") or proj_cur
        bsfx = f" {bcur}" if bcur else ""
        appr = f"{ctx.fmt_amount(b['approved'])}{bsfx}" if pc.is_number(b.get("approved")) else ctx.t("not provided")
        pay_lines.append(f"- `{bid}` {bitem}: {appr}")
    if not linked_budget:
        notes.append(f"no budget lines have vendor `{ctx.entry}`; ask before attaching unlinked budget lines")
    pay_body = "\n".join(pay_lines) if pay_lines else f"- {ctx.t('not provided')}"

    roster_roles = {r.get("slug"): r.get("role") for r in ctx.data.get("roster", []) if isinstance(r, dict) and r.get("slug")}
    owner = v.get("owner")
    owner_role = roster_roles.get(owner) if isinstance(owner, str) else None
    role_rows = [[owner_role or ctx.t("not set"), ctx.person(owner), "{{responsibility}}"]]

    return Filled(
        values={"title": vendor_name},
        sections={
            "Purpose": purpose_line + "\n\n{{purpose}}",
            "Schedule": ctx.md_table(["Milestone", "Start", "Due", "Exit criteria"], sched_rows).strip(),
            "Payment": pay_body,
            "Roles": ctx.md_table(["Role", "Name", "Responsibility"], role_rows).strip(),
        },
        slots={},
        notes=notes,
    )


@generator("product-description")
def generate_product_description(ctx: Ctx) -> Filled:
    g = next(e for e in ctx.data.get("goals", []) if e.get("id") == ctx.entry)
    title = g.get("title") or ctx.entry
    output = g.get("output") or ctx.t("not recorded")
    objs_str = format_id_list(g.get("objectives"), ctx.i18n)

    purpose_body = ctx.t(
        "Deliverable `{id}` ({title}): output {output}; objectives {objectives}.",
        id=ctx.entry,
        title=pc.inline(title),
        output=pc.inline(output),
        objectives=objs_str,
    )

    task_done = set(pc.statuses(ctx.cfg, "tasks", "done"))
    task_dropped = set(pc.statuses(ctx.cfg, "tasks", "closed")) - task_done
    goals_dropped = set(pc.statuses(ctx.cfg, "goals", "closed")) - set(pc.statuses(ctx.cfg, "goals", "done") or task_done)
    child_goals = sorted(
        (cg for cg in ctx.data.get("goals", []) if cg.get("parent") == ctx.entry and cg.get("status") not in goals_dropped),
        key=lambda x: id_number(x.get("id")),
    )
    linked_tasks = sorted(
        (t for t in ctx.data.get("tasks", []) if t.get("goal") == ctx.entry and t.get("status") not in task_dropped),
        key=lambda x: id_number(x.get("id")),
    )
    task_ids = {t.get("id") for t in linked_tasks if t.get("id")}
    linked_reqs = []
    for r in sorted(ctx.data.get("requirements", []), key=lambda x: id_number(x.get("id"))):
        rt = r.get("related_tasks") or []
        rt_list = rt if isinstance(rt, list) else [rt]
        if r.get("status") != "dropped" and any(tid in task_ids for tid in rt_list):
            linked_reqs.append(r)

    parts_lines = []
    for cg in child_goals:
        parts_lines.append(f"- `{cg.get('id')}` {pc.inline(cg.get('title') or ctx.t('not recorded'))}")
    for t in linked_tasks:
        parts_lines.append(f"- `{t.get('id')}` {pc.inline(t.get('title') or ctx.t('not recorded'))}")
    for r in linked_reqs:
        parts_lines.append(f"- `{r.get('id')}` {pc.inline(r.get('title') or ctx.t('not recorded'))}")
    parts_body = "\n".join(parts_lines) if parts_lines else f"- {ctx.t('not recorded')}"

    crit_lines = []
    if g.get("acceptance"):
        crit_lines.append(f"- `{ctx.entry}` {pc.inline(g['acceptance'])}")
    for r in linked_reqs:
        if r.get("acceptance"):
            crit_lines.append(f"- `{r.get('id')}` {pc.inline(r['acceptance'])}")
    crit_body = "\n".join(crit_lines) if crit_lines else f"- {ctx.t('not recorded')}"

    linked_tests = []
    seen_tids = set()
    for tst in sorted(ctx.data.get("tests", []), key=lambda x: id_number(x.get("id"))):
        tst_id = tst.get("id")
        raw_task = tst.get("task")
        tlist = raw_task if isinstance(raw_task, list) else [raw_task]
        matched = any(x in task_ids for x in tlist if x)
        if not matched:
            for t in linked_tasks:
                tt = t.get("tests") or []
                if tst_id in (tt if isinstance(tt, list) else [tt]):
                    matched = True
                    break
        if matched and tst_id not in seen_tids:
            seen_tids.add(tst_id)
            linked_tests.append(tst)

    check_lines = [
        f"- `{tst.get('id')}` {pc.inline(tst.get('title') or ctx.t('not recorded'))}"
        for tst in linked_tests
    ]
    check_body = "\n".join(check_lines) if check_lines else f"- {ctx.t('not recorded')}"

    resp_rows = [[ctx.person(g.get("owner")), ctx.t("not set"), ctx.person(g.get("accepted_by"))]]
    notes = [f"product-description `{ctx.entry}`: Reviewer is not set (no register field holds reviewer)"]

    return Filled(
        values={"title": title},
        sections={
            "Purpose": purpose_body,
            "Parts": parts_body,
            "Quality criteria": crit_body,
            "Check method": check_body,
            "Responsibilities": ctx.md_table(["Producer", "Reviewer", "Approver"], resp_rows).strip(),
        },
        slots={},
        notes=notes,
    )
