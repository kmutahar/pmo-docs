#!/usr/bin/env python3
"""Generate a document from templates and registers.

Usage:
    python3 generate.py <type> [period] [--week] [--as-of YYYY-MM-DD] [--subproject ID] [--title TEXT] [--task ID] [--milestone ID] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--stdout] [--project ROOT]

--subproject is for a doc type with per_subproject: true: it fills {subproject} in the name and keeps only the register entries whose `subproject` field matches.

Exit codes:
    0 written (or printed with --stdout)
    1 register validation failed
    2 usage, config error, unknown task or milestone, a stage window that is missing or too long, or missing template section
    3 document already exists
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402
import docs_audit  # noqa: E402
# Names not used below are re-exported for the tests; importing the _gen_* families fills GENERATORS.
from _gen_common import (  # noqa: E402, F401
    GENERATORS,
    STAGE_TYPES,
    Ctx,
    MissingSection,
    extract_comments,
    fill,
    format_id_list,
    id_number,
    majority_month,
    partition_tasks_by_team,
    percent,
    resolve_stage_window,
    task_sort_key_for,
)
import _gen_close  # noqa: E402, F401
import _gen_govern  # noqa: E402, F401
import _gen_plan  # noqa: E402, F401
import _gen_status  # noqa: E402, F401


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("type", help="document type (e.g. decision-log)")
    ap.add_argument("period", nargs="?", default=None, help="period string (e.g. 2026-03)")
    ap.add_argument("--week", action="store_true", help="use ISO week as period (YYYY-Www)")
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to evaluate period against (default: today)")
    ap.add_argument("--subproject", metavar="ID", help="for a per_subproject doc type: the sub-project the document is about")
    ap.add_argument("--title", help="file name title, as for where.py --title (a second document of one type, e.g. another work order)")
    ap.add_argument("--task", action="append", default=[], metavar="ID", help="work-order only: list just this task (repeatable)")
    ap.add_argument("--milestone", metavar="ID", help="stage-plan and gate-review only: end milestone id whose start..due sets the stage window")
    ap.add_argument("--from", dest="from_date", type=pc.as_of, metavar="YYYY-MM-DD", help="stage-plan and gate-review only: stage start date (YYYY-MM-DD)")
    ap.add_argument("--to", dest="to_date", type=pc.as_of, metavar="YYYY-MM-DD", help="stage-plan and gate-review only: stage end date (YYYY-MM-DD)")
    ap.add_argument("--stdout", action="store_true", help="print document to stdout instead of writing to disk")
    args = ap.parse_args(argv)

    if args.title is not None and not args.title.strip():
        ap.error("title cannot be empty")
    if args.title is not None and ("/" in args.title or pc.BACKSLASH in args.title or ".." in args.title):
        ap.error("title cannot contain '/', '\\' or '..'")
    if args.title is not None and (c := pc.bad_title_chars(args.title)):
        ap.error(f"title cannot contain {c!r} (control characters and ` $ ; & | < > are not allowed)")

    root = Path(args.project).resolve()
    if not root.is_dir():
        ap.error(f"project folder not found: {args.project}")

    cfg = pc.load_config(root)
    draft_lang = pc.languages(cfg)["draft"]
    try:
        i18n = pc.load_i18n(root, cfg, draft_lang)
    except (pc.MissingStringsError, ValueError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2

    doc_types = cfg.get("doc_types", {})
    if args.type not in doc_types:
        ap.error(f"unknown doc type {args.type!r}; known types: {', '.join(sorted(doc_types))}")

    if args.task and args.type != "work-order":
        ap.error("--task is for work-order only")
    if args.type not in STAGE_TYPES and (args.milestone is not None or args.from_date is not None or args.to_date is not None):
        ap.error("--milestone, --from and --to are for stage-plan and gate-review only")

    info = doc_types[args.type]
    if info.get("generator") is not True or args.type not in GENERATORS:
        print(f"ERROR doc type `{args.type}` has no generator configured; the agent drafts this document from its template (references/draft.md)", file=sys.stderr)
        return 2

    if args.type in STAGE_TYPES:
        if args.milestone is not None and not args.milestone.strip():
            ap.error("milestone cannot be empty")
        if args.milestone is None:
            if args.from_date is None and args.to_date is None:
                ap.error(f"{args.type} needs a window: pass --from YYYY-MM-DD --to YYYY-MM-DD, or --milestone ID")
            if args.from_date is None:
                ap.error("--to requires --from (or --milestone)")
            if args.to_date is None:
                ap.error("--from requires --to (or --milestone)")
            if args.from_date > args.to_date:
                ap.error(f"stage start {args.from_date} is after end {args.to_date}")

    try:
        w_start = pc.week_start(cfg)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2

    try:
        period = pc.resolve_period(args.period, args.week, args.as_of, w_start)
    except ValueError as e:
        ap.error(str(e))

    pattern = info.get("name", "{title}.md")
    if "{period}" in pattern or args.period or args.week:
        try:
            window = pc.period_range(period, w_start)
        except ValueError as e:
            ap.error(str(e))
    else:
        month_period = args.as_of.strftime("%Y-%m")
        window = pc.period_range(month_period, w_start)

    if bad := render_views.config_errors(cfg, root=root):
        print("\n".join("ERROR " + e for e in bad), file=sys.stderr)
        return 2

    if err := pc.subproject_error(cfg, args.type, args.subproject):
        ap.error(err)

    data, read_errors = render_views.read_registers(root, cfg)
    val_errors = render_views.validate(data, cfg, root=root)
    all_errors = read_errors + val_errors
    if all_errors:
        for err in all_errors:
            print("ERROR", err, file=sys.stderr)
        return 1

    if args.subproject:
        data = pc.for_subproject(cfg, data, args.subproject)

    if unknown := [t for t in args.task if t not in {e.get("id") for e in data.get("tasks", [])}]:
        print(f"ERROR unknown task {', '.join(map(repr, unknown))}" + (f" in sub-project {args.subproject}" if args.subproject else ""), file=sys.stderr)
        return 2

    milestone_id = args.milestone.strip() if args.milestone is not None else None
    if args.type in STAGE_TYPES:
        stage_window, stage_err = resolve_stage_window(data, milestone_id, args.from_date, args.to_date, args.type)
        if stage_err:
            print(f"ERROR {stage_err}", file=sys.stderr)
            return 2
        window = stage_window

    tpl_name = info.get("template", f"{args.type}.md")
    try:
        tpl_path, tpl_source = pc.find_asset(root, cfg, "templates", tpl_name)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    if not tpl_path.exists():
        print(f"ERROR template {tpl_name} not found", file=sys.stderr)
        return 2

    if tpl_source == "skill" and not i18n.english:
        template_text = pc.localize_template(cfg, args.type, draft_lang, root=root, i18n=i18n)
    else:
        template_text = pc.read(tpl_path)
    names = pc.roster_names(root, cfg)

    ctx = Ctx(
        root=root,
        cfg=cfg,
        doc_type=args.type,
        period=period,
        window=window,
        as_of=args.as_of,
        data=data,
        names=names,
        tasks=tuple(args.task),
        milestone=milestone_id,
        i18n=i18n,
    )

    gen_fn = GENERATORS[args.type]
    filled = gen_fn(ctx)

    # Standard placeholders
    proj_name = cfg.get("project", {}).get("name") or i18n.t("not set")
    proj_manager = pc.person(cfg.get("project", {}).get("manager"), names, i18n=i18n)
    std_values = {
        "project": proj_name,
        "manager": proj_manager,
        "period": period,
        "date": str(args.as_of),
    }
    filled.values = {**std_values, **filled.values}

    try:
        doc_text = fill(template_text, filled, i18n=i18n)
    except MissingSection as e:
        print(f"ERROR template missing section `{e}` required by generator; set `generator: null` in config to draft manually", file=sys.stderr)
        if str(e) == "Risks and issues: changes since last report" and re.search(r"^## Risks and issues[ \t]*$", template_text, re.M):
            print("the template still has the old heading `## Risks and issues`; rename it to `## Risks and issues: changes since last report` (scripts/migrate/0003_status_report_heading.py does it)", file=sys.stderr)
        return 2

    if not i18n.english:
        lang_dir = i18n.meta.get("dir") or "ltr"
        m = re.match(r"\A---\n(.*?)\n---\n", doc_text, flags=re.S)
        if m:
            fm_text = m.group(1)
            extra = []
            if not re.search(r"^lang:", fm_text, flags=re.M):
                extra.append(f"lang: {draft_lang}")
            if not re.search(r"^dir:", fm_text, flags=re.M):
                extra.append(f"dir: {lang_dir}")
            if extra:
                add_block = "\n".join(extra)
                if re.search(r"^status:", fm_text, flags=re.M):
                    new_fm = re.sub(r"^status:.*$", lambda match: match.group(0) + "\n" + add_block, fm_text, count=1, flags=re.M)
                else:
                    new_fm = fm_text + "\n" + add_block
                doc_text = "---\n" + new_fm + "\n---\n" + doc_text[m.end():]

    if hashes := docs_audit.source_hashes(root, cfg, info):
        m = re.match(r"\A---\n(.*?)\n---\n", doc_text, flags=re.S)
        if m:
            fm_text = m.group(1)
            if not re.search(r"^source_hashes:", fm_text, flags=re.M):
                pairs = ", ".join(f'{k}: "{v}"' for k, v in hashes.items())
                hash_line = "source_hashes: {" + pairs + "}"

                def _add_hashes(match):
                    return match.group(0) + "\n" + hash_line

                new_fm = re.sub(r"^status:.*$", _add_hashes, fm_text, count=1, flags=re.M)
                doc_text = "---\n" + new_fm + "\n---\n" + doc_text[m.end():]

    rel_path = pc.doc_rel_path(cfg, args.type, period, args.as_of, title=args.title, subproject=args.subproject)
    pc.check_inside(root, rel_path)
    docs_root = (root / cfg["paths"]["documents"]).resolve()
    if pc.outside(docs_root, (root / rel_path).resolve()):
        print(f"ERROR {rel_path}: must stay inside {cfg['paths']['documents']}", file=sys.stderr)
        return 2
    target_path = root / rel_path

    if not args.stdout and target_path.exists():
        print(f"ERROR {rel_path} already exists, nothing written; run again with --stdout and merge the generated sections into it (references/draft.md, step 6)", file=sys.stderr)
        return 3

    if args.stdout:
        sys.stdout.write(doc_text)
    else:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        pc.safe_write(root, rel_path, doc_text)
        print(f"wrote {rel_path}")

    for note in filled.notes:
        print(f"note: {note}", file=sys.stderr)
    if notice := i18n.fallback_notice():
        print(notice, file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
