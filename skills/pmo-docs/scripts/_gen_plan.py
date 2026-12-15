"""Planning and executing document generators (project-plan, scope-wbs, work-order, stage-plan, capacity-plan)."""
import re

import pmo_common as pc
from _gen_common import (
    Ctx,
    Filled,
    _budget_amounts,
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
)


@generator("project-plan")
def generate_project_plan(ctx: Ctx) -> Filled:
    # 1. Team
    roster = ctx.data.get("roster", [])
    team_rows = []
    for r in roster:
        role = r.get("role") or "not set"
        name = r.get("name") or r.get("slug") or "not set"
        team_rows.append([role, name])
    team_body = pc.md_table(["Role", "Name"], team_rows).strip()

    # 2. Goals
    goals = sorted(ctx.data.get("goals", []), key=lambda p: id_number(p.get("id")))
    goal_blocks = []
    task_done = pc.statuses(ctx.cfg, "tasks", "done")
    task_dropped = set(pc.statuses(ctx.cfg, "tasks", "closed")) - set(task_done)
    for p in goals:
        pid = p.get("id", "")
        title = p.get("title") or "not recorded"
        objectives = p.get("objectives")
        goal_lines = []
        if isinstance(objectives, (list, tuple)):
            for g in objectives:
                if g:
                    goal_lines.append(f"- {pc.inline(g)}")
        elif objectives:
            goal_lines.append(f"- {pc.inline(objectives)}")
        if not goal_lines:
            goal_lines.append("- not recorded")
        goals_text = "\n".join(goal_lines)

        output = p.get("output") or "not recorded"
        dep_str = format_id_list(p.get("depends_on"))
        owner = pc.person(p.get("owner"), ctx.names)
        acceptance = p.get("acceptance") or "not recorded"
        status = p.get("status") or "not recorded"
        due = str(p.get("due")) if p.get("due") else "not set"
        linked = [t for t in ctx.data.get("tasks", []) if t.get("goal") == pid and t.get("status") not in task_dropped]
        tasks_line = f"**Tasks:** {sum(1 for t in linked if t.get('status') in task_done)} of {len(linked)} done\n" if linked else ""

        block = (
            f"### {pid} - {pc.inline(title)}\n"
            f"{goals_text}\n\n"
            f"**Output:** {pc.inline(output)}\n"
            f"**Depends on:** {dep_str}\n"
            f"**Owner:** {pc.inline(owner)}\n"
            f"{tasks_line}"
            f"**Acceptance criteria:** {pc.inline(acceptance)}\n"
            f"**Status:** {pc.inline(status)} - **Due:** {due}"
        )
        goal_blocks.append(block)
    goals_body = "\n\n".join(goal_blocks) if goal_blocks else "- None"

    # 3. Team assignments
    task_closed = pc.statuses(ctx.cfg, "tasks", "closed")
    all_tasks = ctx.data.get("tasks", [])
    open_tasks = [t for t in all_tasks if t.get("status") not in task_closed]

    task_sort_key = task_sort_key_for(ctx.cfg)

    teams_sorted, team_tasks, no_team_tasks = partition_tasks_by_team(open_tasks, ctx.data.get("teams", []))

    team_blocks = []
    for tm in teams_sorted:
        t_list = team_tasks[tm.get("id")]
        if not t_list:
            continue
        heading = tm.get("heading") or tm.get("id") or "Team"
        lead = pc.person(tm.get("owners"), ctx.names)
        output_desc = tm.get("output") or "not recorded"

        groups = {}
        for t in t_list:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)

        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = [f"### {pc.inline(heading)} - {pc.inline(lead)}"]
        for g in sorted_group_names:
            lines.append(f"\n**{pc.inline(g)}**")
            for t in sorted(groups[g], key=task_sort_key):
                title = t.get("title") or "not recorded"
                tid = t.get("id", "")
                lines.append(f"- {pc.inline(title)} `{tid}`")
        lines.append(f"\n**Output:** {pc.inline(output_desc)}")
        team_blocks.append("\n".join(lines))

    if no_team_tasks:
        groups = {}
        for t in no_team_tasks:
            g = t.get("group") or "no group"
            groups.setdefault(g, []).append(t)
        sorted_group_names = sorted(groups.keys(), key=lambda g: (g == "no group", str(g)))
        lines = ["### No team - not set"]
        for g in sorted_group_names:
            lines.append(f"\n**{pc.inline(g)}**")
            for t in sorted(groups[g], key=task_sort_key):
                title = t.get("title") or "not recorded"
                tid = t.get("id", "")
                lines.append(f"- {pc.inline(title)} `{tid}`")
        lines.append("\n**Output:** not recorded")
        team_blocks.append("\n".join(lines))

    team_assignments_body = "\n\n".join(team_blocks) if team_blocks else "- None"

    # 4. Dependencies and sequencing
    dep_rows = []
    for p in goals:
        deps = p.get("depends_on")
        blks = p.get("blocks")
        has_deps = bool(deps if isinstance(deps, (list, tuple)) else (deps and str(deps).strip()))
        has_blks = bool(blks if isinstance(blks, (list, tuple)) else (blks and str(blks).strip()))
        if has_deps or has_blks:
            dep_str = format_id_list(deps)
            blk_str = format_id_list(blks)
            pid = p.get("id") or "not set"
            dep_rows.append([pid, dep_str, blk_str])
    dep_table = pc.md_table(["Goal", "Depends on", "Blocks"], dep_rows).strip()

    # 5. Milestones
    milestones = sorted(ctx.data.get("milestones", []), key=lambda m: id_number(m.get("id")))
    ms_rows = []
    for m in milestones:
        mid = m.get("id") or "not set"
        m_title = m.get("title") or "not recorded"
        m_due = str(m.get("due")) if m.get("due") else "not set"
        m_status = m.get("status") or "not recorded"
        ms_rows.append([mid, m_title, m_due, m_status])
    ms_table = pc.md_table(["ID", "Milestone", "Due", "Status"], ms_rows).strip()

    # 6. Risks
    risks_closed = pc.statuses(ctx.cfg, "risks", "closed")
    all_risks = sorted(ctx.data.get("risks", []), key=lambda r: id_number(r.get("id")))
    risk_rows = []
    for r in all_risks:
        if r.get("status") in risks_closed:
            continue
        rid = r.get("id") or "not set"
        rtitle = r.get("title") or "not recorded"
        prob = r.get("probability") or "not set"
        impact = r.get("impact") or "not set"
        owner = pc.person(r.get("owner"), ctx.names)
        mit = r.get("mitigation") or "not recorded"
        risk_rows.append([rid, rtitle, prob, impact, owner, mit])
    risks_table = pc.md_table(["ID", "Risk", "Probability", "Impact", "Owner", "Mitigation"], risk_rows).strip()

    # 7. Assumptions
    assumptions = sorted(ctx.data.get("assumptions", []), key=lambda a: id_number(a.get("id")))
    asm_lines = []
    for a in assumptions:
        txt = a.get("text") or "not recorded"
        aid = a.get("id", "")
        asm_lines.append(f"- {pc.inline(txt)} `{aid}`")
    assumptions_body = "\n".join(asm_lines) if asm_lines else "- None"

    # 8. Change log
    changes_accepted = pc.statuses(ctx.cfg, "changes", "accepted")
    all_changes = sorted(ctx.data.get("changes", []), key=lambda c: id_number(c.get("id")))
    change_rows = []
    for c in all_changes:
        if c.get("status") not in changes_accepted:
            continue
        c_date = str(c.get("decided_on") or c.get("date") or "not set")
        c_change = c.get("title") or "not recorded"
        c_decided_by = pc.person(c.get("decided_by"), ctx.names)
        change_rows.append([c_date, c_change, c_decided_by])
    change_log_table = pc.md_table(["Date", "Change", "Decided by"], change_rows).strip()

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


def _wbs_tree(goals, tasks, names):
    """(tree lines, dictionary rows, notes) from the kept goals and tasks (dropped ones already left out).
    A number is its id-order position unless the entry has a typed `wbs`, which wins; a computed number skips numbers a typed wbs already holds.
    Siblings are listed in final-number order. A child of a dropped parent moves up to its goal."""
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
                lines.append(f"{'  ' * depth}- {num} No goal")
                walk(children["nogoal"], num + ".", depth + 1)
                continue
            lines.append(f"{'  ' * depth}- {num} {pc.inline(e.get('title') or 'not recorded')} ({e['id']})")
            if kind == "g":
                val = lambda v: v if v not in (None, "", []) else "not set"
                rows.append([num, val(e.get("title")), val(e.get("output")), val(e.get("acceptance")), pc.person(e.get("owner"), names)])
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
        owners = list(dict.fromkeys(pc.person(t.get("owner"), ctx.names) for t in ts if t.get("owner")))
        ids = list(dict.fromkeys([t.get("id") for t in ts] + [r for t in ts for r in reqs_of_task.get(t.get("id"), [])]))
        parts = [
            f"{t['wbs']} {pc.inline(t.get('title') or 'not recorded')}" if _wbs_key(t.get("wbs")) is not None
            else pc.inline(t.get("title") or "not recorded")
            for t in ts
        ]
        rows.append([group_wbs_map[g] or "not set", g, "; ".join(parts),
                     ", ".join(owners) or "not set", "not set", code_list(ids)])

    goal_dropped = set(pc.statuses(ctx.cfg, "goals", "closed")) - set(pc.statuses(ctx.cfg, "tasks", "done"))  # goals use the task statuses
    tree, dictionary, tree_notes = _wbs_tree([g for g in ctx.data.get("goals", []) if g.get("status") not in goal_dropped], tasks, ctx.names)

    notes = ["Work breakdown: the Milestone column is not set because tasks carry no milestone link"] if rows else []
    notes += tree_notes
    if no_owner := sum(1 for t in tasks if not t.get("owner")):
        notes.append(f"{no_owner} tasks have no owner")

    return Filled(
        values={},
        sections={
            "Work breakdown": pc.md_table(["WBS", "Deliverable", "Parts", "Owner", "Milestone", "Tasks and requirements"], rows).strip(),
            "WBS tree": "\n".join(tree) or "- None",
            "WBS dictionary": pc.md_table(["WBS", "Deliverable", "Description", "Acceptance", "Owner"], dictionary).strip(),
        },
        slots={},
        notes=notes,
        optional={"WBS tree", "WBS dictionary"},  # added in template_version 2; an older override still generates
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
    for t in open_tasks:
        by_person.setdefault(pc.person(t.get("owner"), ctx.names), []).append(t)

    roster_order = [pc.person(r.get("slug"), ctx.names) for r in ctx.data.get("roster", [])]
    order = [p for p in roster_order if p in by_person]
    order += sorted(p for p in by_person if p not in order and p != "not set") + (["not set"] if "not set" in by_person else [])

    prio_list = ctx.cfg.get("vocab", {}).get("priority_order") or []
    prio_rank = {p: i for i, p in enumerate(prio_list)}

    def task_key(t):
        p = prio_rank.get(t.get("priority"), len(prio_list))
        d = str(t.get("due") or "")
        return (p, not d, d, id_number(t.get("id")))

    # one table (structure_check wants a table directly under `## Tasks`), grouped by person
    rows = [[f"{t.get('title') or 'not recorded'} `{t.get('id', '')}`", p, str(t.get("due") or "not set")]
            for p in order for t in sorted(by_person[p], key=task_key)]

    dues = [str(t["due"]) for t in open_tasks if t.get("due")]
    if missing_due := sum(1 for t in open_tasks if not t.get("due")):
        notes.append(f"{missing_due} open tasks have no due date")

    return Filled(
        values={"lead": pc.inline(", ".join(order)) or "not set", "due date": max(dues) if dues else "not set"},
        sections={"Tasks": pc.md_table(["Task", "Owner", "Due"], rows).strip()},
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
        ms_title = pc.inline(end_ms.get("title") or "not recorded") if end_ms else "not recorded"
        end_ms_label = f"`{ctx.milestone}` {ms_title}"
    else:
        end_ms_label = "not set"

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
            f"`{m.get('id')}`" if m.get("id") else "not set",
            m.get("title") or "not recorded",
            str(m.get("start")) if m.get("start") else "not set",
            str(m.get("due")) if m.get("due") else "not set",
            pc.person(m.get("owner"), ctx.names),
            m.get("exit_criteria") or "not set",
            m.get("status") or "not recorded",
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
            f"`{t.get('id')}`" if t.get("id") else "not set",
            t.get("title") or "not recorded",
            format_id_list(t.get("goal")),
            pc.person(t.get("owner"), ctx.names),
            str(t.get("start")) if t.get("start") else "not set",
            str(t.get("due")) if t.get("due") else "not set",
            t.get("priority") or "not set",
            t.get("status") or "not recorded",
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
            f"`{g.get('id')}`" if g.get("id") else "not set",
            g.get("title") or "not recorded",
            g.get("output") or "not recorded",
            g.get("acceptance") or "not set",
            pc.person(g.get("owner"), ctx.names),
            str(g.get("due")) if g.get("due") else "not set",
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
        person_name = pc.person(slug, ctx.names)
        role = roster_roles.get(slug) or "not set"
        for month in months:
            cap = cap_lookup.get((slug, month))
            wd = cap.get("working_days") if cap else None
            ld = cap.get("leave_days") if cap else None
            has_wd = pc.is_number(wd)
            has_ld = pc.is_number(ld)
            wd_str = pc.fmt_amount(wd) if has_wd else "not provided"
            ld_str = pc.fmt_amount(ld) if has_ld else "not provided"
            avail_str = pc.fmt_amount(wd - ld) if (has_wd and has_ld) else "not provided"
            open_count = sum(
                1 for d, _, _, t in stage_tasks
                if d.strftime("%Y-%m") == month and slug in _owner_slugs(t.get("owner"))
            )
            cap_rows.append([person_name, role, month, wd_str, ld_str, avail_str, str(open_count)])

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
        amt = lambda v: pc.fmt_amount(v) if v is not None else "not provided"  # noqa: E731
        budget_rows.append([
            f"`{b.get('id')}`" if b.get("id") else "not set",
            b.get("item") or "not recorded",
            b.get("category") or "not set",
            str(b.get("period")),
            amt(appr),
            amt(act),
            amt(comm),
            amt(forecast),
        ])
    budget_body = (f"Amounts in {currency}.\n\n" if currency else "") + pc.md_table(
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
                f"`{tst.get('id')}`" if tst.get("id") else "not set",
                tst.get("title") or "not recorded",
                format_id_list(matched),
                tst.get("kind") or "not set",
                tst.get("status") or "not recorded",
                pc.person(tst.get("owner"), ctx.names),
            ])

    return Filled(
        values={
            "start": str(w_start),
            "end": str(w_end),
            "milestone": end_ms_label,
        },
        sections={
            "Deliverables": pc.md_table(["ID", "Deliverable", "Output", "Acceptance", "Owner", "Due"], goal_rows).strip(),
            "Milestones": pc.md_table(["ID", "Milestone", "Start", "Due", "Owner", "Exit criteria", "Status"], ms_rows).strip(),
            "Tasks": pc.md_table(["ID", "Task", "Goal", "Owner", "Start", "Due", "Priority", "Status"], task_rows).strip(),
            "Team and capacity": pc.md_table(["Person", "Role", "Month", "Working days", "Leave", "Available days", "Open tasks"], cap_rows).strip(),
            "Budget": budget_body,
            "Tests": pc.md_table(["ID", "Test", "Task", "Kind", "Status", "Owner"], test_rows).strip(),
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
        who = "unassigned" if slug is None else pc.person(slug, ctx.names)
        if n_est < n_open:
            notes.append(f"{who}: {n_open - n_est} of {n_open} open tasks have no `estimate_days`")
        pos = avail is not None and avail > 0
        rows.append([
            who,
            pc.fmt_amount(wd) if pc.is_number(wd) else "not provided",
            pc.fmt_amount(ld) if pc.is_number(ld) else "not provided",
            pc.fmt_amount(avail) if avail is not None else "not provided",
            str(n_open),
            pc.fmt_amount(est) if n_est else "not provided",
            pc.fmt_amount(n_open / avail) if pos else "not provided",
            f"{round(100 * est / avail)}%" if pos and n_est else "not provided",
        ])
    if shared:
        notes.append(f"tasks with several owners count in full for each owner: {', '.join(sorted(shared, key=id_number))}")
    return Filled(
        values={},
        sections={"Capacity by person": pc.md_table(["Person", "Working days", "Leave", "Available days", "Open tasks", "Estimated days", "Tasks per available day", "Load"], rows).strip()},
        slots={},
        notes=notes,
    )
