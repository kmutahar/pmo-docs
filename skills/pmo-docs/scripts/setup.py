#!/usr/bin/env python3
"""Set up the project's pmo/ folder deterministically.

Exit codes: 0 ok, 1 the new registers failed validation or pmo/bin/pmo exists and differs from the skill's, 2 usage, a schema_version newer than the skill, or config paths that leave the project.
"""
import argparse
import contextlib
import io
import json
import shutil
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402


ALLOW_SCRIPTS = ("where", "render_views", "structure_check", "docs_audit", "parity_check",
                 "overdue", "team_review", "generate", "snapshot", "finish", "register")
IGNORE_NOTE = "# Claude Code permission rules for pmo-docs: they hold this machine's paths, so each person keeps their own"
SETTINGS = ".claude/settings.local.json"  # per-person: the rules hold this machine's skill path


def permissions(project, write):
    """Claude Code approves allowed-tools only in the turn that loads the skill; project rules last."""
    rules = [f"Bash(python3 {pc.SKILL}/scripts/{s}.py *)" for s in ALLOW_SCRIPTS] + [f"Read(/{pc.SKILL}/**)"]  # a leading // means an absolute path; one / is relative to the project
    dest = Path(project) / SETTINGS
    pc.check_inside(project, SETTINGS)
    try:
        data = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else {}
        allow = data.setdefault("permissions", {}).setdefault("allow", [])
        if not isinstance(allow, list):
            raise ValueError("permissions.allow is not a list")
    except (ValueError, AttributeError, OSError) as e:
        print(f"{SETTINGS} is not readable ({e}); fix it, nothing written", file=sys.stderr)
        return 2
    new = [r for r in rules if r not in allow]
    print(f"file: {SETTINGS} (this project only, not shared; added to the project's .gitignore)")
    for r in rules:
        print(("kept:  " if r not in new else "add:   ") + r)
    if not new:
        return 0
    if not write:
        print("nothing written: ask the user, then run again with --yes")
        return 0
    allow.extend(new)
    dest.parent.mkdir(exist_ok=True)
    pc.safe_write(project, SETTINGS, json.dumps(data, indent=2) + "\n")
    gi = Path(project) / ".gitignore"
    old = pc.read(gi) if gi.exists() else ""
    if not any(l.strip() in (SETTINGS, "/" + SETTINGS) for l in old.splitlines()):
        gap = "" if not old.strip() else ("\n" if old.endswith("\n") else "\n\n")  # one blank line before the comment
        pc.safe_write(project, ".gitignore", old + gap + IGNORE_NOTE + "\n" + SETTINGS + "\n")
        print(f"updated: .gitignore ({SETTINGS})")
    print(f"written: {len(new)} rule(s). Run again after a skill update (the skill path changes)")
    return 0


def _requote_hint(root):
    """Say how many register entries use old quoting (a skill update changed it); silent when none or unreadable."""
    try:
        import register
        cfg = pc.load_config(root)
        plan, _ = register.requote_plan(root.resolve(), cfg)
    except (pc.yaml.YAMLError, ValueError, OSError, KeyError, TypeError, SystemExit):
        return
    total = sum(n for _, n, _ in plan)
    if total:
        print(f"{total} register entr{'y uses' if total == 1 else 'ies use'} old quoting: run register.py requote (a dry run), then --apply")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--name", default=None, help="project name")
    ap.add_argument("--manager", default=None, help="project manager name")
    ap.add_argument("--priority-order", default=None,
                    help="comma-separated priority order (most urgent first)")
    ap.add_argument("--week-start", choices=pc.WEEKDAYS, default="monday",
                    help="first day of the week (default monday)")
    ap.add_argument("--stage", choices=pc.STAGES, default="active",
                    help="project stage (default active); pre-project needs no manager or team yet")
    ap.add_argument("--launcher", action="store_true",
                    help="write or replace only pmo/bin/pmo")
    ap.add_argument("--permissions", action="store_true",
                    help="show the allow rules for this skill's read-only scripts; with --yes, add them to the project's .claude/settings.local.json and ignore it in git")
    ap.add_argument("--yes", action="store_true", help="with --permissions: write the rules (ask the user first)")
    args = ap.parse_args(argv)

    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")

    if args.permissions:
        return permissions(args.project, args.yes)

    launcher_src = pc.SKILL / "assets" / "starter" / "bin" / "pmo"
    launcher_dest = Path(args.project) / "pmo" / "bin" / "pmo"

    if args.launcher:
        pc.check_inside(args.project, "pmo/bin/pmo")
        if launcher_dest.exists():
            if launcher_dest.read_bytes() != launcher_src.read_bytes():
                shutil.copyfile(launcher_src, launcher_dest)
                launcher_dest.chmod(0o755)
                print("updated: pmo/bin/pmo")
                return 0
            print("kept: pmo/bin/pmo")
            return 0
        launcher_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(launcher_src, launcher_dest)
        launcher_dest.chmod(0o755)
        print("created: pmo/bin/pmo")
        return 0

    priority_order = None
    if args.priority_order is not None:
        parts = [p.strip() for p in args.priority_order.split(",")]
        if any(not p for p in parts):
            ap.error(f"invalid --priority-order: {args.priority_order!r}")
        priority_order = parts

    cfg_file = Path(args.project) / pc.CONFIG
    if cfg_file.exists():
        try:
            mine = pc.yaml.safe_load(pc.read(cfg_file)) or {}
        except (pc.yaml.YAMLError, UnicodeDecodeError, OSError) as e:
            err_line = str(e).splitlines()[0] if str(e).splitlines() else str(e)
            print(f"pmo/config.yaml is not readable ({err_line}); fix or delete it", file=sys.stderr)
            return 2
        print("already set up: pmo/config.yaml exists, nothing written")
        v = mine.get("schema_version", 1) if isinstance(mine, dict) else 1
        if not isinstance(v, int):
            v = 1
        if v == pc.SCHEMA_VERSION:
            print("schema_version is current")
            _requote_hint(Path(args.project))
        elif v < pc.SCHEMA_VERSION:
            print("a migration is due: run scripts/migrate/0001_pad_ids.py (pads ids to project.id_width, then sets schema_version 2), then 0002_goals_register.py and 0003_status_report_heading.py")
        else:
            print("the skill is out of date, update it")
            return 2
        return 0

    cfg = pc.load_config(args.project, must_exist=False)
    paths = cfg["paths"]
    reg_dir = Path(args.project) / paths["registers"]
    house_rules_file = Path(args.project) / paths["house_rules"]
    docs_dir = Path(args.project) / paths["documents"]

    targets = [
        pc.CONFIG.as_posix(),
        paths["house_rules"],
        f"{paths['documents']}/.gitkeep",
        "pmo/.gitignore",
        "pmo/inbox/.gitignore",
        "pmo/inbox/.ignore",
        "pmo/bin/pmo",
    ]
    starter_dir = pc.SKILL / "assets" / "starter" / "registers"
    for r in cfg.get("registers", {}).values():
        rf = r.get("file")
        if rf and (starter_dir / rf).exists():
            targets.append(f"{paths['registers']}/{rf}")

    for rel in targets:
        pc.check_inside(args.project, rel)

    if launcher_dest.exists() and launcher_dest.read_bytes() != launcher_src.read_bytes():
        print("pmo/bin/pmo already exists and differs: delete it, or run setup.py --launcher after setup to replace it", file=sys.stderr)
        return 1

    actions = []

    reg_dir.mkdir(parents=True, exist_ok=True)
    for name, r in cfg.get("registers", {}).items():
        rf = r["file"]
        dest = reg_dir / rf
        rel_dest = f"{paths['registers']}/{rf}"
        if dest.exists():
            actions.append(f"kept: {rel_dest}")
        else:
            src = starter_dir / rf
            if src.exists():
                shutil.copyfile(src, dest)
                actions.append(f"created: {rel_dest}")

    rel_hr = paths["house_rules"]
    if house_rules_file.exists():
        actions.append(f"kept: {rel_hr}")
    else:
        house_rules_file.parent.mkdir(parents=True, exist_ok=True)
        content = (
            "# House rules\n\n"
            "This project's own rules go here.\n\n"
            "How these rules rank against the skill's rules, including the safety rules and the definition of done, is set in the skill's SKILL.md (House rules and lookup).\n"
        )
        pc.safe_write(args.project, rel_hr, content)
        actions.append(f"created: {rel_hr}")

    docs_dir.mkdir(parents=True, exist_ok=True)
    gitkeep = docs_dir / ".gitkeep"
    rel_gitkeep = f"{paths['documents']}/.gitkeep"
    if gitkeep.exists():
        actions.append(f"kept: {rel_gitkeep}")
    else:
        pc.safe_write(args.project, rel_gitkeep, "")
        actions.append(f"created: {rel_gitkeep}")

    inbox_ignore = "pmo/inbox/.gitignore"  # the user's drop folder for chat exports and notes: the folder stays, its contents are never committed
    if (Path(args.project) / inbox_ignore).exists():
        actions.append(f"kept: {inbox_ignore}")
    else:
        (Path(args.project) / "pmo" / "inbox").mkdir(parents=True, exist_ok=True)
        pc.safe_write(args.project, inbox_ignore, "*\n!.gitignore\n!.ignore\n")
        actions.append(f"created: {inbox_ignore}")
    inbox_visible = "pmo/inbox/.ignore"  # ripgrep, fd and agent search tools read .ignore after .gitignore: "!*" shows the files to them
    if (Path(args.project) / inbox_visible).exists():
        actions.append(f"kept: {inbox_visible}")
    else:
        pc.safe_write(args.project, inbox_visible, "!*\n")
        actions.append(f"created: {inbox_visible}")

    gitignore_file = Path(args.project) / "pmo" / ".gitignore"
    wanted = [".me"]
    if not gitignore_file.exists():
        pc.safe_write(args.project, "pmo/.gitignore", "\n".join(wanted) + "\n")
        actions.append("created: pmo/.gitignore")
    else:
        existing = pc.read(gitignore_file)
        have = {line.strip() for line in existing.splitlines()}
        missing = [w for w in wanted if w not in have]
        if not missing:
            actions.append("kept: pmo/.gitignore")
        else:
            sep = "" if (not existing or existing.endswith("\n")) else "\n"
            pc.safe_write(args.project, "pmo/.gitignore", existing + sep + "\n".join(missing) + "\n")
            actions.append("updated: pmo/.gitignore")

    if launcher_dest.exists():
        actions.append("kept: pmo/bin/pmo")
    else:
        launcher_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(launcher_src, launcher_dest)
        launcher_dest.chmod(0o755)
        actions.append("created: pmo/bin/pmo")

    cfg_file.parent.mkdir(parents=True, exist_ok=True)
    mine = {
        "schema_version": pc.SCHEMA_VERSION,
        "project": {
            "name": args.name,
            "manager": args.manager,
        },
    }
    if args.week_start != "monday":
        mine["project"]["week_start"] = args.week_start
    if args.stage != "active":
        mine["project"]["stage"] = args.stage
    if priority_order is not None:
        mine["vocab"] = {"priority_order": priority_order}

    pc.safe_write(args.project, pc.CONFIG.as_posix(), pc.yaml.safe_dump(mine, sort_keys=False, allow_unicode=True))
    actions.append(f"created: {pc.CONFIG.as_posix()}")

    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = render_views.main(["--project", str(args.project)])
    except SystemExit as e:
        code = e.code or 0
        if isinstance(code, str):
            out.write(code + "\n")
            code = 1
    if code != 0:
        for act in actions:
            print(act)
        sys.stdout.write(out.getvalue())
        print("views not written: fix the errors above, then run render_views.py")
        return 1

    for act in actions:
        print(act)
    print()
    print("next: add your first tasks, or draft the project charter")
    print("optional hook line: pmo/bin/pmo render_views --check")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
