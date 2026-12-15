#!/usr/bin/env python3
"""Filter register entries. Prints a Markdown table or ids. Writes nothing.

Usage:
    python3 query.py (--register NAME | --all) [--owner SLUG] [--status STATUS] [--open | --closed] [--period PERIOD]
                     [--overdue] [--blocked] [--tag TAG] [--subproject ID] [--priority LEVEL] [--goal ID]
                     [--format table|ids] [--as-of YYYY-MM-DD] [--project ROOT]

Every filter given must match (AND). A filter works on a register that has its field (`--owner` needs `owner`,
`--status` and `--open`/`--closed` need `status`, `--period` `period`, `--tag` `tags`, `--subproject` `subproject`,
`--priority` `priority`, `--goal` `goal`, `--overdue` `due`). With `--register` a filter the register lacks is an error
(exit 2); with `--all` such registers are skipped, and if no register supports all given filters that is also an error
(exit 2). A register with no entries counts as empty.
"Open" means the status is not one of the register's `closed` statuses in the config; `--overdue` means open with a `due`
date before the as-of date (default today). `--blocked` applies to tasks only: a task whose status is in
`registers.tasks.blocked` OR that waits on an open `depends_on` task or `dependency` entry, as overdue.py and health.py count it.
`--format ids` prints one id per line (`slug` for roster), `table` (default) prints Register, ID, Title, Owner, Status and Due.
Exit codes: 0 query ran (an empty result is fine), 2 usage error, unknown register, a filter the register lacks, missing project
folder, a config the skill refuses or a register that is not valid YAML.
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
from overdue import open_entries, waiting_on  # noqa: E402

FILTERS = {"owner": "owner", "status": "status", "open": "status", "closed": "status", "period": "period", "overdue": "due",
           "tag": "tags", "subproject": "subproject", "priority": "priority", "goal": "goal"}
TITLES = ("title", "text", "name", "item", "summary", "heading", "deliverable", "resource", "vendor", "id")


def ident(e):
    return e.get("id") or e.get("slug") or ""


def query(root, cfg, name, args):
    """Entries of register `name` that pass every filter, sorted by id."""
    fields = cfg["registers"][name].get("fields", [])
    vals = {
        "owner": args.owner, "status": args.status, "open": args.open, "closed": args.closed,
        "period": args.period, "overdue": args.overdue, "tag": args.tag,
        "subproject": args.subproject, "priority": args.priority, "goal": args.goal,
    }
    used = [f for f in FILTERS if vals[f]]
    if args.blocked and name != "tasks":
        return None, "--blocked applies to the tasks register only"
    missing = sorted({FILTERS[f] for f in used if FILTERS[f] not in fields})
    if missing:
        return None, f"register {name} has no field {', '.join(missing)}"
    closed = cfg["registers"][name].get("closed", [])
    waits = waiting_on(root, cfg, open_entries(root, cfg, name)) if args.blocked else {}
    blocked = pc.statuses(cfg, "tasks", "blocked")
    keep = []
    for e in pc.load_register(root, cfg, name):
        is_open = e.get("status") not in closed
        try:
            due = pc.to_date(e.get("due"))
        except ValueError:
            due = None
        tags = e.get("tags") if isinstance(e.get("tags"), list) else [e.get("tags")]
        if ((args.owner and e.get("owner") != args.owner)
                or (args.status and e.get("status") != args.status)
                or (args.open and not is_open) or (args.closed and is_open)
                or (args.period and str(e.get("period")) != args.period)
                or (args.overdue and not (is_open and due and due < args.as_of))
                or (args.blocked and not (is_open and (e.get("status") in blocked or waits.get(e.get("id")))))
                or (args.tag and args.tag not in tags)
                or (args.subproject and e.get("subproject") != args.subproject)
                or (args.priority and e.get("priority") != args.priority)
                or (args.goal and e.get("goal") != args.goal)):
            continue
        keep.append(e)
    return sorted(keep, key=lambda e: (pc.id_num(ident(e)), str(ident(e)))), None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--register", metavar="NAME", help="register to query (see registers in pmo/config.yaml)")
    ap.add_argument("--all", action="store_true", help="query every register that has the fields the filters need")
    ap.add_argument("--owner", metavar="SLUG")
    ap.add_argument("--status", metavar="STATUS")
    ap.add_argument("--open", action="store_true", help="status is not one of the register's closed statuses")
    ap.add_argument("--closed", action="store_true", help="status is one of the register's closed statuses")
    ap.add_argument("--period", metavar="PERIOD")
    ap.add_argument("--overdue", action="store_true", help="open and due before the as-of date")
    ap.add_argument("--blocked", action="store_true", help="tasks only: blocked status, or waiting on an open depends_on or dependency")
    ap.add_argument("--tag", metavar="TAG")
    ap.add_argument("--subproject", metavar="ID")
    ap.add_argument("--priority", metavar="LEVEL")
    ap.add_argument("--goal", metavar="ID")
    ap.add_argument("--format", choices=("table", "ids"), default="table")
    ap.add_argument("--as-of", dest="as_of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to compare against (default: today)")
    args = ap.parse_args(argv)
    if bool(args.register) == args.all:
        ap.error("give exactly one of --register NAME or --all")
    if args.open and args.closed:
        ap.error("--open and --closed cannot be used together")
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    cfg = pc.load_config(args.project)
    if args.register and args.register not in cfg["registers"]:
        ap.error(f"unknown register {args.register!r}; known: {', '.join(cfg['registers'])}")
    out, matched = [], 0
    try:
        for name in [args.register] if args.register else cfg["registers"]:
            found, err = query(args.project, cfg, name, args)
            if err:
                if args.register:
                    ap.error(err)
                continue
            matched += 1
            out += [(name, e) for e in found or []]
    except (pc.yaml.YAMLError, AttributeError, ValueError) as e:  # a register that is not `name:` plus a list of maps
        print(f"ERROR a register is not readable ({str(e).splitlines()[0]}); run render_views.py to see which", file=sys.stderr)
        return 2
    if args.all and matched == 0:
        ap.error("no register has all fields required by the given filters")
    if args.format == "ids":
        print("\n".join(str(ident(e)) for _, e in out))
    else:
        title = lambda e: next((e[k] for k in TITLES if e.get(k)), "")  # noqa: E731
        print(pc.md_table(["Register", "ID", "Title", "Owner", "Status", "Due"],
                          [(n, ident(e), title(e), e.get("owner"), e.get("status"), e.get("due")) for n, e in out]), end="")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
