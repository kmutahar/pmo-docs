#!/usr/bin/env python3
"""One-screen project health summary, from the registers. Writes nothing.

Usage:
    python3 health.py [--project ROOT] [--as-of YYYY-MM-DD]

Prints the RAG status with its reason, open and overdue counts for tasks (also blocked), actions and milestones,
the open issues and risks, the entry count of every register that has entries (open entries in brackets), and the
documents that are stale (a register or setting they were made from changed since they were finished).
"Open" means the entry's status is not one of the register's `closed` statuses in the config. The RAG rule is the
weekly-status one (`pmo_common.rag`).
Exit codes: 0 summary printed, 2 usage error, missing project folder, a config the skill refuses or a register that is not valid YAML.
"""
import argparse
import datetime
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
from docs_audit import audit  # noqa: E402
from overdue import open_entries, waiting_on  # noqa: E402


def metrics(root, cfg, as_of):
    names = [n for n in cfg["registers"] if pc.load_register(root, cfg, n)]
    opened = {n: open_entries(root, cfg, n) for n in names}
    late = lambda n: sum(1 for e in opened.get(n, []) if e["_due"] and e["_due"] < as_of)  # noqa: E731
    waits = waiting_on(root, cfg, opened.get("tasks", []))
    blocked = sum(1 for t in opened.get("tasks", []) if t.get("status") in pc.statuses(cfg, "tasks", "blocked") or waits[t.get("id")])
    rag, why = pc.rag(cfg, as_of, *(pc.load_register(root, cfg, n) for n in ("tasks", "milestones", "issues", "risks")))
    stale = audit(root, cfg, as_of)[1]["stale"]
    return {
        "rag": rag,
        "rag_reason": why,
        "tasks_open": len(opened.get("tasks", [])),
        "tasks_overdue": late("tasks"),
        "tasks_blocked": blocked,
        "actions_open": len(opened.get("actions", [])),
        "actions_overdue": late("actions"),
        "milestones_open": len(opened.get("milestones", [])),
        "milestones_overdue": late("milestones"),
        "issues_open": len(opened.get("issues", [])),
        "risks_open": len(opened.get("risks", [])),
        "registers": [(n, len(pc.load_register(root, cfg, n)), len(opened[n])) for n in names],
        "stale": stale,
        "opened": opened,
    }


def summary(root, cfg, as_of):
    m = metrics(root, cfg, as_of)
    stale = m["stale"]
    lines = [
        f"# Health - as of {as_of}",
        "",
        f"RAG: {m['rag']} ({m['rag_reason']})",
        f"Tasks: {m['tasks_open']} open, {m['tasks_overdue']} overdue, {m['tasks_blocked']} blocked",
        f"Actions: {m['actions_open']} open, {m['actions_overdue']} overdue",
        f"Milestones: {m['milestones_open']} open, {m['milestones_overdue']} overdue",
        f"Issues open: {m['issues_open']}, risks open: {m['risks_open']}",
        "Registers: " + ", ".join(f"{n} {total} ({open_n})" for n, total, open_n in m["registers"]),
        f"Stale documents: {len(stale)}",
    ]
    return "\n".join(lines + [f"- {pc.inline(s)}" for s in stale[:5]] + ([f"- ... and {len(stale) - 5} more (docs_audit.py lists all)"] if len(stale) > 5 else []))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to compare against (default: today)")
    args = ap.parse_args(argv)
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    try:
        text = summary(args.project, pc.load_config(args.project), args.as_of)
    except (pc.yaml.YAMLError, AttributeError, ValueError) as e:  # a register that is not `name:` plus a list of maps
        print(f"ERROR a register is not readable ({str(e).splitlines()[0]}); run render_views.py to see which", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
