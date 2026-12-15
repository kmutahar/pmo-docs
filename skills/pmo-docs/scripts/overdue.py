#!/usr/bin/env python3
"""Overdue work, from the registers. Prints Markdown tables.

Usage:
    python3 overdue.py [--project ROOT] [--as-of YYYY-MM-DD] [--days N]

Lists open tasks and actions whose due date is before the as-of date, milestones that are
overdue or due within N days inclusive (default 14), open issues by severity and open risks.
Blocked tasks and open tasks with no due date have their own tables. A task is blocked when its status is in
`registers.tasks.blocked` or while an entry it lists in `depends_on` (tasks) or `dependency` (dependencies) is open;
the "Waiting on" column names those open entries.
"Open" means the entry's status is not one of the register's `closed` statuses in the config.
When the vendors register exists, open vendors whose `renewal` or `end` date is before the as-of date or within N days
inclusive are listed under "Vendor renewals and contract ends", one row per date, sorted by date (Days: negative once past).
When `project.overdue_after_days` is set, open risks and issues raised more than that many days before the as-of date are listed
under "Risks and issues open past the limit", oldest first. An entry with no readable `raised` date is left out.
Tasks are sorted by days late, then by vocab.priority_order. Issues are sorted most severe first:
the vocab named by the issues register's `severity` enum is listed least severe first, so it is
read from the end. An entry whose `due` is not a date gets a row under "Bad due dates". A
missing register counts as empty.
Exit codes: 0 report printed, 2 usage error, missing project folder or a register that is not valid YAML.
"""
import argparse
import datetime
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402


def table(head, rows, i18n=None):
    unset = i18n.t("not set") if i18n is not None else "not set"
    headers = [i18n.t(h) for h in head] if i18n is not None else head
    return pc.md_table(headers, [[unset if c is None else c for c in r] for r in rows], i18n=i18n)


def open_entries(root, cfg, name):
    """Entries of a register whose status is not closed, each with a parsed `_due` (None when unset or bad)
    and `_bad` (the raw value of a due date that does not parse, else None)."""
    closed = cfg["registers"].get(name, {}).get("closed", [])
    out = []
    for e in pc.load_register(root, cfg, name):
        if e.get("status") in closed:
            continue
        try:
            due, bad = pc.to_date(e.get("due")), None
        except ValueError:
            due, bad = None, e.get("due")
        out.append({**e, "_due": due, "_bad": bad})
    return out


def waiting_on(root, cfg, tasks):
    """{task id: ids of open tasks (`depends_on`) and open dependencies (`dependency`) it waits for}. `tasks` are the open tasks."""
    open_ids = {"depends_on": {t.get("id") for t in tasks}, "dependency": {e.get("id") for e in open_entries(root, cfg, "dependencies")}}
    as_list = lambda v: v if isinstance(v, list) else [v]  # noqa: E731
    return {t.get("id"): [str(x) for f, ids in open_ids.items() for x in as_list(t.get(f)) if x in ids] for t in tasks}


def vendor_dates(root, cfg, as_of, limit):
    """Rows (entry, date field, date) of open vendors whose renewal or end date is on or before `limit`, sorted by date.
    None when the vendors register file does not exist. A date that does not parse is skipped (render_views.py reports it)."""
    reg = cfg["registers"].get("vendors")
    if not reg or not (Path(root) / cfg["paths"]["registers"] / reg["file"]).exists():
        return None
    rows = []
    for v in open_entries(root, cfg, "vendors"):
        for field in ("renewal", "end"):
            try:
                d = pc.to_date(v.get(field))
            except ValueError:
                continue
            if d and d <= limit:
                rows.append((v, field, d))
    return sorted(rows, key=lambda x: (x[2], pc.id_num(x[0].get("id")), x[1]))


def past_limit(entries, as_of, limit):
    """Rows (entry, raised date) of the entries raised more than `limit` days before `as_of`, oldest first."""
    rows = []
    for e in entries:
        try:
            raised = pc.to_date(e.get("raised"))
        except ValueError:
            continue
        if raised and (as_of - raised).days > limit:
            rows.append((e, raised))
    return sorted(rows, key=lambda x: (x[1], str(x[0].get("id"))))


def report(root, cfg, as_of, days, i18n=None):
    if i18n is None:
        i18n = pc.load_i18n(root, cfg, fallback=True)
    t = i18n.t
    en = i18n.enum
    num = i18n.num
    order = cfg["vocab"].get("priority_order") or []
    prio = lambda t: order.index(t["priority"]) if t.get("priority") in order else len(order)  # noqa: E731
    by_id = lambda e: (pc.id_num(e.get("id")), str(e.get("id")))  # noqa: E731
    tasks, acts, ms = (open_entries(root, cfg, n) for n in ("tasks", "actions", "milestones"))
    bad = [(n, e.get("id"), e["_bad"]) for n, es in (("tasks", tasks), ("actions", acts), ("milestones", ms)) for e in es if e["_bad"] is not None]
    waits = waiting_on(root, cfg, tasks)
    blocked = sorted((x for x in tasks if x.get("status") in pc.statuses(cfg, "tasks", "blocked") or waits[x.get("id")]), key=by_id)
    undated = sorted((x for x in tasks if x["_due"] is None and x["_bad"] is None), key=by_id)
    tasks = sorted((x for x in tasks if x["_due"] and x["_due"] < as_of), key=lambda x: (x["_due"], prio(x), by_id(x)))
    acts = sorted((a for a in acts if a["_due"] and a["_due"] < as_of), key=lambda a: (a["_due"], by_id(a)))
    limit = as_of + datetime.timedelta(days=days)
    ms = sorted((m for m in ms if m["_due"] and m["_due"] <= limit), key=lambda m: (m["_due"], by_id(m)))
    vendors = vendor_dates(root, cfg, as_of, limit)
    sev_vocab = cfg["registers"].get("issues", {}).get("enums", {}).get("severity")
    sev = list(reversed(render_views.allowed(cfg, sev_vocab) if sev_vocab else []))  # vocab is least severe first
    issues = sorted(open_entries(root, cfg, "issues"),
                    key=lambda i: (sev.index(i.get("severity")) if i.get("severity") in sev else len(sev), by_id(i)))
    risks = sorted(open_entries(root, cfg, "risks"), key=by_id)
    out = [
        f"# {t('Overdue - as of {as_of}', as_of=as_of)}\n",
        t("Overdue tasks: {tasks}, open actions past due: {actions}, milestones due within {days} days or overdue: {milestones}, open issues: {issues}, open risks: {risks}",
          tasks=num(len(tasks)), actions=num(len(acts)), days=num(days), milestones=num(len(ms)), issues=num(len(issues)), risks=num(len(risks))) + "\n",
        f"## {t('Overdue tasks')}\n",
        table(["ID", "Task", "Owner", "Due", "Days late", "Priority"],
              [(x.get("id"), x.get("title"), x.get("owner"), x["_due"], num((as_of - x["_due"]).days), en("priority_order", x.get("priority")) if x.get("priority") is not None else None) for x in tasks], i18n),
        f"## {t('Open actions past due')}\n",
        table(["ID", "Action", "Owner", "Due"], [(a.get("id"), a.get("text"), a.get("owner"), a["_due"]) for a in acts], i18n),
        f"## {t('Milestones due within {days} days or overdue', days=num(days))}\n",
        table(["ID", "Milestone", "Due", "Status"], [(m.get("id"), m.get("title"), m["_due"], en("task_status", m.get("status")) if m.get("status") is not None else None) for m in ms], i18n),
        f"## {t('Open issues by severity')}\n",
        table(["ID", "Issue", "Severity", "Owner", "Status"],
              [(i.get("id"), i.get("title"), en("issue_severity", i.get("severity")) if i.get("severity") is not None else None, i.get("owner"), en("issue_status", i.get("status")) if i.get("status") is not None else None) for i in issues], i18n),
        f"## {t('Open risks')}\n",
        table(["ID", "Risk", "Probability", "Impact", "Owner", "Status"],
              [(r.get("id"), r.get("title"), en("risk_level", r.get("probability")) if r.get("probability") is not None else None, en("risk_level", r.get("impact")) if r.get("impact") is not None else None, r.get("owner"), en("risk_status", r.get("status")) if r.get("status") is not None else None) for r in risks], i18n),
        f"## {t('Blocked tasks')}\n",
        table(["ID", "Task", "Owner", "Due", "Priority", "Waiting on"],
              [(x.get("id"), x.get("title"), x.get("owner"), x["_due"], en("priority_order", x.get("priority")) if x.get("priority") is not None else None, ", ".join(waits[x.get("id")]) or None)
               for x in blocked], i18n),
        f"## {t('Tasks with no due date')}\n",
        table(["ID", "Task", "Owner", "Status", "Priority"],
              [(x.get("id"), x.get("title"), x.get("owner"), en("task_status", x.get("status")) if x.get("status") is not None else None, en("priority_order", x.get("priority")) if x.get("priority") is not None else None) for x in undated], i18n),
    ]
    max_age = (cfg.get("project") or {}).get("overdue_after_days")
    if max_age is not None:
        out += [f"## {t('Risks and issues open past the limit')}\n",
                table(["ID", "Title", "Owner", "Status", "Raised", "Days open"],
                      [(e.get("id"), e.get("title"), e.get("owner"), e.get("status"), d, num((as_of - d).days))
                       for e, d in past_limit(risks + issues, as_of, max_age)], i18n)]
    if vendors is not None:
        out += [f"## {t('Vendor renewals and contract ends')}\n",
                table(["ID", "Vendor", "Item", "Owner", "Date", "Which", "Days"],
                      [(v.get("id"), v.get("vendor"), v.get("item"), v.get("owner"), d, t(f), num((d - as_of).days)) for v, f, d in vendors], i18n)]
    if bad:
        out += [f"## {t('Bad due dates')}\n", table(["Register", "ID", "Due"], [(n if i18n.english else t(n.capitalize()), i, d) for n, i, d in bad], i18n)]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to compare against (default: today)")
    ap.add_argument("--days", type=int, default=14, help="milestone and vendor window in days (default: 14)")
    args = ap.parse_args(argv)
    if args.days < 0:
        ap.error("--days cannot be negative")
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    cfg = pc.load_config(args.project)
    try:
        i18n = pc.load_i18n(args.project, cfg, fallback=True)
    except (pc.MissingStringsError, ValueError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    try:
        text = report(args.project, cfg, args.as_of, args.days, i18n=i18n)
    except (pc.yaml.YAMLError, AttributeError, ValueError) as e:  # a register that is not `name:` plus a list of maps
        print(f"ERROR a register is not readable ({str(e).splitlines()[0]}); run render_views.py to see which", file=sys.stderr)
        return 2
    print(text)
    if notice := i18n.fallback_notice():
        print(notice, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
