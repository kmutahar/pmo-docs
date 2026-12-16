#!/usr/bin/env python3
"""Read-only roll-up across several pmo-docs project folders. Writes nothing.

Usage:
    python3 portfolio.py --projects DIR [DIR ...] [--as-of YYYY-MM-DD] [--project DIR]

Reads only the project folders named after --projects (never scans parent folders and never reads --project,
which is accepted only because pmo/bin/pmo always passes it). Prints one Markdown table with each project's
name, stage, RAG, overdue tasks, open High/Critical risks, next open milestone by due date and stale documents.
Exit codes: 0 table printed, 2 usage error, missing folder, folder without pmo/config.yaml, refused config or unreadable register.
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
from health import metrics  # noqa: E402
from render_views import risk_rating  # noqa: E402


HEADERS = ["Project", "Stage", "RAG", "Overdue tasks", "Open high/critical risks", "Next milestone", "Stale documents"]


def _next_milestone(milestones):
    dated = [m for m in milestones if m.get("_due")]
    if not dated:
        return "none"
    ms = min(dated, key=lambda m: (m["_due"], str(m.get("id") or "")))
    parts = []
    if ms.get("id"):
        parts.append(f"`{ms['id']}`")
    if ms.get("title"):
        parts.append(str(ms["title"]))
    label = " ".join(parts)
    return f"{label} ({ms['_due']})" if label else str(ms["_due"])


def rollup(projects, as_of):
    rows = []
    for raw in projects:
        root = Path(raw)
        if not root.is_dir():
            raise ValueError(f"project folder not found: {raw}")
        if not (root / "pmo" / "config.yaml").is_file():
            raise ValueError(f"pmo/config.yaml not found in: {raw}")
        cfg = pc.load_config(root)
        try:
            m = metrics(root, cfg, as_of)
        except (pc.yaml.YAMLError, AttributeError, ValueError) as e:
            raise ValueError(f"{raw}: a register is not readable ({str(e).splitlines()[0]}); run render_views.py there to see which") from e
        proj = cfg.get("project") or {}
        name = proj.get("name") or root.name
        stage = proj.get("stage") or "active"
        levels = (cfg.get("vocab") or {}).get("risk_level") or []
        high_risks = sum(1 for r in m["opened"].get("risks", []) if risk_rating(r, levels)[0] in ("High", "Critical"))
        next_ms = _next_milestone(m["opened"].get("milestones", []))
        rows.append([name, stage, m["rag"], m["tasks_overdue"], high_risks, next_ms, len(m["stale"])])
    return f"# Portfolio - as of {as_of}\n\n" + pc.md_table(HEADERS, rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projects", nargs="+", required=True, metavar="DIR",
                    help="project folders to roll up (each must contain pmo/config.yaml)")
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to compare against (default: today)")
    pc.add_project_arg(ap)
    args = ap.parse_args(argv)
    try:
        text = rollup(args.projects, args.as_of)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
