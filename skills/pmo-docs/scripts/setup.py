#!/usr/bin/env python3
"""Set up the project's pmo/ folder deterministically.

On a project that exists, it changes nothing and says whether pmo/ is behind the skill. `--update` brings it up to date (`--update --dry-run` lists the changes and writes nothing):
due migrations, missing inbox files, the launcher, old quoting, the views, then skill_version. It stops at the first failure and sets skill_version last, so a rerun redoes what is left.
Exit codes: 0 ok, 1 the new registers failed validation, --update found a file in the views folder that the skill did not write (nothing is updated), or pmo/bin/pmo exists and differs from the skill's, 2 usage, a schema_version or skill_version newer than the skill, config paths that leave the project, a config the skill refuses, a skill_version that cannot be written, or a migration that failed (its own exit code; a failed requote returns register.py's).
"""
import argparse
import contextlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import register  # noqa: E402
import render_views  # noqa: E402


ALLOW_SCRIPTS = ("where", "render_views", "structure_check", "docs_audit", "parity_check",
                 "overdue", "health", "query", "team_review", "generate", "snapshot", "finish", "register", "read_sheet", "export", "glossary_terms")
IGNORE_NOTE = "# Claude Code permission rules for pmo-docs: they hold this machine's paths, so each person keeps their own"
SETTINGS = ".claude/settings.local.json"  # per-person: the rules hold this machine's skill path
# target schema_version -> its migration scripts, in the order --update runs them. 0001 comes last: it is the only one that sets schema_version
# (and does it last), so a failure anywhere leaves it behind and a rerun redoes them all.
MIGRATIONS = {2: ("0002_goals_register.py", "0003_status_report_heading.py", "0001_pad_ids.py")}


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
    if total := pc.requote_count(root):
        print(f"{total} register entr{'y uses' if total == 1 else 'ies use'} old quoting: run register.py requote (a dry run), then --apply")


def update(root, v, dry):
    """--update, in order. skill_version is set last, so a failure leaves the project behind and a rerun redoes what is left. With dry nothing is written."""
    changes = []
    add = {"created": "add", "updated": "update"}

    def note(text):
        changes.append(text)
        print(text)

    def check_config():
        cfg = pc.load_config(root)
        if bad := render_views.config_errors(cfg, root=root):
            print("\n".join("ERROR " + e for e in bad), file=sys.stderr)
            return 2
        return 0

    due = [s for target, scripts in MIGRATIONS.items() if v < target for s in scripts]  # worked out before any runs
    if dry and due:  # the real run would hit a refused config at the first migration
        try:
            bad = render_views.config_errors(pc.load_config(root), root=root)
        except SystemExit:  # load_config printed why
            bad = ["the config is refused"]
        if bad:
            print("\n".join("ERROR " + e for e in bad) + "\nthe update may stop here: fix first")
            return 1
    if not due and (code := check_config()):  # migrations may rewrite old config keys first (e.g. 0002)
        return code

    try:  # before a migration rewrites anything: the views come last and would stop there
        with contextlib.redirect_stderr(io.StringIO()):
            blocked = render_views.handwritten_views(root, pc.load_config(root), renamed=("goals",) if due else ())
    except (SystemExit, KeyError, TypeError):  # an old config a migration still has to fix
        blocked = []
    if blocked:
        print("\n".join("ERROR " + e for e in blocked) + "\nnothing was updated", file=sys.stderr)
        return 1

    if dry:
        print("dry run, nothing is written; --update would:")

    for s in due:
        note(f"run: scripts/migrate/{s}")
        if not dry:
            sys.stdout.flush()
            cmd = [sys.executable, str(pc.SKILL / "scripts" / "migrate" / s), "--project", str(root), *(["--yes"] if s.startswith("0001") else [])]
            if code := subprocess.run(cmd).returncode:
                print(f"{s} failed (exit {code}): stopped, skill_version not set; fix it and run --update again", file=sys.stderr)
                return code
    if due and not dry and (code := check_config()):
        return code
    for verb, rel in pc.add_safe_files(root, write=not dry):
        if verb != "kept":
            note(f"{add[verb]}: {rel}")
    if (verb := pc.sync_launcher(root, write=not dry)) != "kept":
        note(f"{add[verb]}: pmo/bin/pmo")
    if n := pc.requote_count(root):
        note(f"requote: {n} register entr{'y' if n == 1 else 'ies'}" + (" (counted before the migrations)" if dry and due else ""))
        if not dry and (code := register.main(["--project", str(root), "requote", "--apply"])):
            print("requote failed: stopped, skill_version not set; fix the errors above, then run --update again", file=sys.stderr)
            return code
    if dry:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            stale = due or render_views.main(["--project", str(root), "--check"], warn_quoting=False)
        if errors := [l for l in buf.getvalue().splitlines() if l.startswith("ERROR") and not l.startswith("ERROR stale view:")]:
            print("\n".join(errors) + "\n--update would stop at the views: fix the registers first")
            return 1
        if stale:
            note("rewrite: the views")
    elif code := render_views.main(["--project", str(root)], warn_quoting=False):
        print("views not written: fix the errors above, then run --update again", file=sys.stderr)
        return code
    old, new = pc.own_config(root).get("skill_version"), pc.skill_version()
    if old != new:
        note(f"set: skill_version {old or 'none'} -> {new}")
        if not dry and not pc.set_skill_version(root):
            print(f'could not add skill_version to pmo/config.yaml (is it a flow map?): add the line skill_version: "{new}" by hand', file=sys.stderr)
            return 2
    if dry and not changes:
        print("nothing: pmo/ is current")
    return 0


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
                    help="show the allow rules for this skill's own scripts (some of them write inside the project); with --yes, add them to the project's .claude/settings.local.json and ignore it in git")
    ap.add_argument("--yes", action="store_true", help="with --permissions: write the rules (ask the user first)")
    ap.add_argument("--update", action="store_true",
                    help="bring an existing project up to date with the skill: due migrations, missing inbox files, the launcher, old quoting, the views, then skill_version (it rewrites data: ask the user first)")
    ap.add_argument("--dry-run", action="store_true", help="with --update: list the changes and write nothing")
    args = ap.parse_args(argv)
    if args.dry_run and not args.update:
        ap.error("--dry-run goes with --update")

    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")

    if args.permissions:
        return permissions(args.project, args.yes)

    if args.launcher:
        print(f"{pc.sync_launcher(args.project)}: pmo/bin/pmo")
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
            mine = pc.load_yaml(pc.read(cfg_file)) or {}
        except (pc.yaml.YAMLError, ValueError, UnicodeDecodeError, OSError) as e:
            err_line = str(e).splitlines()[0] if str(e).splitlines() else str(e)
            print(f"pmo/config.yaml is not readable ({err_line}); fix or delete it", file=sys.stderr)
            return 2
        if not args.update:
            print("already set up: pmo/config.yaml exists, nothing written")
        raw_v = mine.get("schema_version", 1) if isinstance(mine, dict) else None
        if args.update and (not isinstance(mine, dict) or type(raw_v) is not int or raw_v < 1):
            pc.load_config(args.project)  # reports the exact config error to stderr and exits 2
            return 2
        v = raw_v if type(raw_v) is int else 1
        if v > pc.SCHEMA_VERSION or pc.version_cmp(args.project) > 0:
            print("the skill is out of date, update the skill" + ("; nothing written" if args.update else ""))
            return 2
        if args.update:
            return update(Path(args.project), v, args.dry_run)
        if v == pc.SCHEMA_VERSION:
            print("schema_version is current")
            _requote_hint(Path(args.project))
        else:
            scripts = [s for target, ss in MIGRATIONS.items() if v < target for s in ss]
            print(f"a migration is due ({', then '.join(scripts)}): {pc.setup_cmd(args.project)} --update runs it, add --dry-run to see the changes first")
        if pc.version_cmp(args.project) < 0:
            print(f"pmo/ is behind the skill: run {pc.setup_cmd(args.project)} --update --dry-run to see what an update changes")
        return 0
    if args.update:
        print("no pmo/config.yaml here: nothing to update; set the project up first", file=sys.stderr)
        return 2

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

    if pc.sync_launcher(args.project, write=False) == "updated":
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

    actions += [f"{verb}: {rel}" for verb, rel in pc.add_safe_files(args.project)]
    actions.append(f"{pc.sync_launcher(args.project)}: pmo/bin/pmo")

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
    pc.set_skill_version(args.project)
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
