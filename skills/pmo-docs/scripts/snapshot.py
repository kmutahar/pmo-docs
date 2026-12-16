#!/usr/bin/env python3
"""Write a snapshot of the registers, for `where.py --delta` and the status report.

Usage:
    python3 snapshot.py [--as-of YYYY-MM-DD] [--project ROOT]

Writes <paths.snapshots>/<date>.json (default date: today; a snapshot of the same day is replaced). It holds each register's hash, for the tasks, risks, issues and actions registers only each entry's id and status (no titles or other text), and optional git_head / git_heads commit ids when the project or configured subprojects.<id>.repo folders are git repositories. Prints the path.

Exit codes: 0 ok, 2 usage, a config the skill refuses, or a register that cannot be read.
"""
import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
from docs_audit import register_hash  # noqa: E402

TRACKED = ("tasks", "risks", "issues", "actions")


def _git_head(folder: Path):
    """Return the commit SHA at HEAD for a git repository folder, or None."""
    if not folder.is_dir():
        return None
    try:
        res = subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"],
                             capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return None
    sha = res.stdout.strip()
    return sha if res.returncode == 0 and sha else None


def take(root, cfg, day):
    """The snapshot of the registers as a dict."""
    entries = {}
    for r in TRACKED:
        if r in cfg["registers"]:
            entries[r] = {str(e["id"]): str(e.get("status", "none")) for e in pc.load_register(root, cfg, r) if isinstance(e, dict) and "id" in e}
    snap = {"date": str(day), "hashes": {r: register_hash(root, cfg, r) for r in sorted(cfg["registers"])}, "entries": entries}
    root_path = Path(root)
    if head := _git_head(root_path):
        snap["git_head"] = head
    git_heads = {}
    for sid, block in sorted((cfg.get("subprojects") or {}).items()):
        if not isinstance(block, dict):
            continue
        repo = block.get("repo")
        if not isinstance(repo, str) or not repo.strip() or pc.outside(root_path, repo):
            continue
        sub_dir = (root_path / repo).resolve()
        if (sub_dir / ".git").exists():
            if sub_head := _git_head(sub_dir):
                git_heads[sid] = sub_head
    if git_heads:
        snap["git_heads"] = git_heads
    return snap


def changes(root, cfg, as_of):
    """(date of the latest snapshot dated before as_of, or None; {(kind, register): [(id, old status, new status)]}).
    kind is changed, added or removed; the status of an absent side is None. Registers missing from the snapshot or the config are skipped."""
    d = Path(root) / cfg["paths"]["snapshots"]
    files = sorted(f for f in d.glob("????-??-??.json") if f.stem < str(as_of)) if d.is_dir() else []
    if not files:
        return None, {}
    try:
        loaded = json.loads(pc.read(files[-1]))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"{files[-1].name}: corrupt snapshot ({str(e).splitlines()[0]})") from e
    if not isinstance(loaded, dict) or not isinstance(loaded.get("entries"), dict):
        raise ValueError(f"{files[-1].name}: corrupt snapshot (expected a JSON object with an `entries` map)")
    old = loaded["entries"]
    if not all(isinstance(old[r], dict) for r in TRACKED if r in old):
        raise ValueError(f"{files[-1].name}: corrupt snapshot (each register in `entries` must be an id-to-status map)")
    new = take(root, cfg, as_of)["entries"]
    out = {}
    for r in TRACKED:
        if r in old and r in new:
            o, n = old[r], new[r]
            for kind, rows in (("changed", [(i, o[i], n[i]) for i in n if i in o and o[i] != n[i]]),
                               ("added", [(i, None, n[i]) for i in n if i not in o]),
                               ("removed", [(i, o[i], None) for i in o if i not in n])):
                if rows:
                    out[kind, r] = rows
    return files[-1].stem, out


def trend(root, cfg, start, end):
    """[(date, {register: {status: count}})] for the snapshots dated start..end (inclusive), oldest first.
    Registers missing from a snapshot are left out of its dict."""
    d = Path(root) / cfg["paths"]["snapshots"]
    rows = []
    for f in sorted(d.glob("????-??-??.json")) if d.is_dir() else []:
        if not str(start) <= f.stem <= str(end):
            continue
        try:
            entries = json.loads(pc.read(f)).get("entries")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError) as e:
            raise ValueError(f"{f.name}: corrupt snapshot ({str(e).splitlines()[0]})") from e
        if not isinstance(entries, dict) or not all(isinstance(entries[r], dict) for r in TRACKED if r in entries):
            raise ValueError(f"{f.name}: corrupt snapshot (each register in `entries` must be an id-to-status map)")
        counts = {}
        for r in TRACKED:
            if r in entries:
                counts[r] = {}
                for st in entries[r].values():
                    counts[r][str(st)] = counts[r].get(str(st), 0) + 1
        rows.append((f.stem, counts))
    return rows


def delta(root, cfg, as_of):
    """Output lines for what changed since the latest snapshot dated before as_of; one line `delta: no snapshot` when there is none."""
    since, found = changes(root, cfg, as_of)
    if since is None:
        return ["delta: no snapshot"]
    show = {"changed": lambda i, o, n: f"{i} {o}->{n}", "added": lambda i, o, n: f"{i} {n}", "removed": lambda i, o, n: f"{i} {o}"}
    return [f"delta: since {since}"] + [f"{k}_{r}: {', '.join(show[k](*map(pc.inline, row)) for row in rows)}" for (k, r), rows in found.items()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(), metavar="YYYY-MM-DD", help="snapshot date (default: today)")
    args = ap.parse_args(argv)
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    cfg = pc.load_config(args.project)
    rel = f"{cfg['paths']['snapshots']}/{args.as_of}.json"
    try:
        snap = take(args.project, cfg, args.as_of)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    pc.check_inside(args.project, rel)
    (Path(args.project) / rel).parent.mkdir(parents=True, exist_ok=True)
    pc.safe_write(args.project, rel, json.dumps(snap, indent=2, sort_keys=True) + "\n")
    print(rel)
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
