#!/usr/bin/env python3
"""Generate a document from templates and registers.

Usage:
    python3 generate.py <type> [period] [--week] [--as-of YYYY-MM-DD] [--subproject ID] [--title TEXT] [--task ID] [--milestone ID] [--entry ID] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--stdout] [--project ROOT]
    python3 generate.py --check FILE [--project ROOT]

--subproject is for a doc type with per_subproject: true: it fills {subproject} in the name and keeps only the register entries whose `subproject` field matches.

Exit codes:
    0 written (or printed with --stdout), or --check in sync
    1 register validation failed, or --check found generated sections that differ
    2 usage, config error, unknown task or milestone, a stage window that is missing or too long, missing template section, or --check on a translation or a document without generated_with
    3 document already exists
"""
import argparse
import datetime
import re
import shlex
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
    section_matches,
    split_sections,
    sub_values,
    task_sort_key_for,
)
import _gen_close  # noqa: E402, F401
import _gen_govern  # noqa: E402, F401
import _gen_manage  # noqa: E402, F401
import _gen_plan  # noqa: E402, F401
import _gen_status  # noqa: E402, F401


def _format_generated_with(args) -> str:
    """Format the generator flags as a shell-quoted string, always including --as-of."""
    parts = []
    if args.week:
        parts.append("--week")
    if args.subproject:
        parts.extend(["--subproject", shlex.quote(args.subproject)])
    if args.title is not None:
        parts.extend(["--title", shlex.quote(args.title)])
    for t in args.task:
        parts.extend(["--task", shlex.quote(t)])
    if args.milestone is not None:
        parts.extend(["--milestone", shlex.quote(args.milestone.strip())])
    if args.entry is not None:
        parts.extend(["--entry", shlex.quote(args.entry.strip())])
    if args.from_date is not None:
        parts.extend(["--from", str(args.from_date)])
    if args.to_date is not None:
        parts.extend(["--to", str(args.to_date)])
    parts.extend(["--as-of", str(args.as_of)])
    return " ".join(parts)


def _insert_fm_line(doc_text: str, key: str, line: str) -> str:
    """Insert a front-matter line right after `status:` if `key:` is not already present."""
    m = re.match(r"\A---\n(.*?)\n---\n", doc_text, flags=re.S)
    if not m:
        return doc_text
    fm_text = m.group(1)
    if re.search(rf"^{re.escape(key)}:", fm_text, flags=re.M):
        return doc_text
    if re.search(r"^status:", fm_text, flags=re.M):
        new_fm = re.sub(r"^status:.*$", lambda match: match.group(0) + "\n" + line, fm_text, count=1, flags=re.M)
    else:
        new_fm = fm_text + "\n" + line
    return "---\n" + new_fm + "\n---\n" + doc_text[m.end():]


def _add_gen_flags(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--week", action="store_true", help="use ISO week as period (YYYY-Www)")
    ap.add_argument("--as-of", type=pc.as_of, default=datetime.date.today(),
                    metavar="YYYY-MM-DD", help="date to evaluate period against (default: today)")
    ap.add_argument("--subproject", metavar="ID", help="for a per_subproject doc type: the sub-project the document is about")
    ap.add_argument("--title", help="file name title, as for where.py --title (a second document of one type, e.g. another work order)")
    ap.add_argument("--task", action="append", default=[], metavar="ID", help="work-order only: list just this task (repeatable)")
    ap.add_argument("--milestone", metavar="ID", help="stage-plan and gate-review only: end milestone id whose start..due sets the stage window")
    ap.add_argument("--entry", metavar="ID", help="one-per-entry doc types only (doc_types.<type>.entry): the register entry id")
    ap.add_argument("--from", dest="from_date", type=pc.as_of, metavar="YYYY-MM-DD", help="stage-plan, gate-review and retrospective: window start date (YYYY-MM-DD)")
    ap.add_argument("--to", dest="to_date", type=pc.as_of, metavar="YYYY-MM-DD", help="stage-plan, gate-review and retrospective: window end date (YYYY-MM-DD)")


def _build_doc(ap: argparse.ArgumentParser, root: Path, cfg: dict, args):
    """Validate and generate a document in memory. Returns (exit_code, doc_text, filled, i18n, period)."""
    draft_lang = pc.languages(cfg)["draft"]
    try:
        i18n = pc.load_i18n(root, cfg, draft_lang)
    except (pc.MissingStringsError, ValueError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2, None, None, None, None

    doc_types = cfg.get("doc_types", {})
    if args.type not in doc_types:
        ap.error(f"unknown doc type {args.type!r}; known types: {', '.join(sorted(doc_types))}")

    if args.task and args.type != "work-order":
        ap.error("--task is for work-order only")
    if args.type not in STAGE_TYPES and args.milestone is not None:
        ap.error("--milestone is for stage-plan and gate-review only")
    if args.type not in (*STAGE_TYPES, "retrospective") and (args.from_date is not None or args.to_date is not None):
        ap.error("--from and --to are for stage-plan, gate-review and retrospective only")

    info = doc_types[args.type]
    if info.get("generator") is not True or args.type not in GENERATORS:
        print(f"ERROR doc type `{args.type}` has no generator configured; the agent drafts this document from its template (references/draft.md)", file=sys.stderr)
        return 2, None, None, None, None

    entry_reg = info.get("entry")
    if args.entry is not None and not entry_reg:
        print(f"ERROR --entry is not used for `{args.type}`", file=sys.stderr)
        return 2, None, None, None, None
    if entry_reg and (args.entry is None or not args.entry.strip()):
        prefix = cfg.get("registers", {}).get(entry_reg, {}).get("prefix", "")
        hint = f" ({prefix}...)" if prefix else ""
        print(f"ERROR `{args.type}` needs --entry ID from `{entry_reg}`{hint}", file=sys.stderr)
        return 2, None, None, None, None
    entry_id = args.entry.strip() if args.entry is not None else None

    if args.type == "retrospective" and (args.from_date is not None or args.to_date is not None):
        if args.from_date is None:
            ap.error("--to requires --from")
        if args.to_date is None:
            ap.error("--from requires --to")
        if args.from_date > args.to_date:
            ap.error(f"start {args.from_date} is after end {args.to_date}")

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
        return 2, None, None, None, None

    try:
        period = pc.resolve_period(args.period, args.week, args.as_of, w_start)
    except ValueError as e:
        ap.error(str(e))
    retro_range = args.type == "retrospective" and args.from_date is not None
    if retro_range and not args.period:
        period = args.to_date.strftime("%Y-%m")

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
        return 2, None, None, None, None

    if err := pc.subproject_error(cfg, args.type, args.subproject):
        ap.error(err)

    data, read_errors = render_views.read_registers(root, cfg)
    val_errors = render_views.validate(data, cfg, root=root)
    all_errors = read_errors + val_errors
    if all_errors:
        for err in all_errors:
            print("ERROR", err, file=sys.stderr)
        return 1, None, None, None, None

    if args.subproject:
        data = pc.for_subproject(cfg, data, args.subproject)

    if unknown := [t for t in args.task if t not in {e.get("id") for e in data.get("tasks", [])}]:
        print(f"ERROR unknown task {', '.join(map(repr, unknown))}" + (f" in sub-project {args.subproject}" if args.subproject else ""), file=sys.stderr)
        return 2, None, None, None, None

    if entry_reg and entry_id is not None:
        valid_ids = {e.get("id") for e in data.get(entry_reg, []) if e.get("id")}
        if entry_id not in valid_ids:
            prefix = cfg.get("registers", {}).get(entry_reg, {}).get("prefix", "")
            hint = f" ({prefix}...)" if prefix else ""
            print(f"ERROR `{args.type}`: unknown entry {entry_id!r}; needs a {entry_reg} id{hint}", file=sys.stderr)
            return 2, None, None, None, None

    milestone_id = args.milestone.strip() if args.milestone is not None else None
    if args.type in STAGE_TYPES:
        stage_window, stage_err = resolve_stage_window(data, milestone_id, args.from_date, args.to_date, args.type)
        if stage_err:
            print(f"ERROR {stage_err}", file=sys.stderr)
            return 2, None, None, None, None
        window = stage_window
    elif args.type == "retrospective" and args.from_date is not None and args.to_date is not None:
        window = (args.from_date, args.to_date)

    tpl_name = info.get("template", f"{args.type}.md")
    try:
        tpl_path, tpl_source = pc.find_asset(root, cfg, "templates", tpl_name)
    except ValueError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2, None, None, None, None
    if not tpl_path.exists():
        print(f"ERROR template {tpl_name} not found", file=sys.stderr)
        return 2, None, None, None, None

    if tpl_source == "skill" and not i18n.english:
        template_text = pc.localize_template(cfg, args.type, draft_lang, root=root, i18n=i18n)
    else:
        template_text = pc.read(tpl_path)
    if retro_range:  # the body line only; front matter `period` stays a value --check can read back
        template_text = re.sub(r"(?m)^(\*\*[^\n]*\*\*) \{\{period\}\}$", rf"\g<1> {args.from_date}..{args.to_date}", template_text)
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
        entry=entry_id,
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
        return 2, None, None, None, None

    doc_text = re.sub(r"(?m)^last_updated:.*$", f'last_updated: "{args.as_of}"', doc_text, count=1)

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
        pairs = ", ".join(f'{k}: "{v}"' for k, v in hashes.items())
        doc_text = _insert_fm_line(doc_text, "source_hashes", "source_hashes: {" + pairs + "}")

    gen_with = _format_generated_with(args).replace("\\", "\\\\").replace('"', '\\"')
    doc_text = _insert_fm_line(doc_text, "generated_with", f'generated_with: "{gen_with}"')

    return 0, doc_text, filled, i18n, period


def _generated_headings(filled, fresh_sections: dict[str, str], i18n) -> list[str]:
    """Return the headings in fresh_sections that were produced by the generator."""
    wanted = []
    seen = set()

    def _add(h: str):
        if h in fresh_sections and h not in seen:
            seen.add(h)
            wanted.append(h)

    for key in filled.sections:
        loc = i18n.t(key) if i18n is not None and not i18n.english else key
        _add(sub_values(loc, filled.values))
        _add(sub_values(key, filled.values))

    for block in filled.extra.values():
        for line in block.splitlines():
            if line.startswith("## "):
                _add(line[3:].strip())

    for block in filled.slots.values():
        for line in block.splitlines():
            if line.startswith("## "):
                _add(line[3:].strip())

    return wanted


def _run_check(ap: argparse.ArgumentParser, root: Path, cfg: dict, file_arg: str) -> int:
    target = Path(file_arg)
    if not target.is_absolute():
        target = root / target
    target = target.resolve()
    if pc.outside(root, target):
        print(f"ERROR {file_arg} is outside the project folder", file=sys.stderr)
        return 2
    if not target.is_file():
        print(f"ERROR document not found: {file_arg}", file=sys.stderr)
        return 2

    existing_text = pc.read(target)
    fm, _ = pc.split_front_matter(existing_text)
    if not isinstance(fm, dict):
        print(f"ERROR {file_arg} has no YAML front matter", file=sys.stderr)
        return 2

    if tr_of := fm.get("translation_of"):
        print(
            f"ERROR {file_arg} is a translation (of {tr_of}); "
            "run --check on the original draft and parity_check.py on the translation",
            file=sys.stderr,
        )
        return 2

    doc_type = fm.get("type")
    if not isinstance(doc_type, str) or not doc_type:
        print(f"ERROR {file_arg} has no `type` in front matter", file=sys.stderr)
        return 2

    gen_with = fm.get("generated_with")
    if not isinstance(gen_with, str) or not gen_with.strip():
        print(
            f"ERROR {file_arg} has no `generated_with` in front matter; "
            f"regenerate with --stdout passing --as-of YYYY-MM-DD (and any --week, --subproject, --title, --task, --milestone or --from/--to flags used)",
            file=sys.stderr,
        )
        return 2

    try:
        tokens = shlex.split(gen_with)
    except ValueError as e:
        print(f"ERROR {file_arg}: invalid `generated_with` ({e})", file=sys.stderr)
        return 2

    flag_parser = argparse.ArgumentParser(prog="generate.py", add_help=False)
    _add_gen_flags(flag_parser)
    try:
        gen_args = flag_parser.parse_args(tokens)
    except SystemExit:
        print(f"ERROR {file_arg}: invalid flags in `generated_with`: {gen_with!r}", file=sys.stderr)
        return 2

    gen_args.type = doc_type
    raw_period = fm.get("period")
    gen_args.period = str(raw_period).strip() if raw_period is not None and str(raw_period).strip() else None

    code, fresh_text, filled, i18n, _ = _build_doc(ap, root, cfg, gen_args)
    if code != 0:
        return code

    fresh_sections = split_sections(fresh_text)
    existing_sections = split_sections(existing_text)
    headings = _generated_headings(filled, fresh_sections, i18n)

    diffs = []
    for h in headings:
        if h not in existing_sections:
            diffs.append(h)
        elif not section_matches(fresh_sections[h], existing_sections[h]):
            diffs.append(h)

    label = target.relative_to(root).as_posix()
    if diffs:
        for h in diffs:
            print(f"diff: {label}: {h}")
        return 1
    print(f"in sync: {label}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("type", nargs="?", default=None, help="document type (e.g. decision-log)")
    ap.add_argument("period", nargs="?", default=None, help="period string (e.g. 2026-03)")
    _add_gen_flags(ap)
    ap.add_argument("--stdout", action="store_true", help="print document to stdout instead of writing to disk")
    ap.add_argument("--check", metavar="FILE", help="check a generated document's generated sections against the registers without writing")
    args = ap.parse_args(argv)

    root = Path(args.project).resolve()
    if not root.is_dir():
        ap.error(f"project folder not found: {args.project}")

    cfg = pc.load_config(root)

    if args.check:
        if args.type or args.period or args.stdout or args.week or args.subproject or args.title is not None or args.task or args.milestone is not None or args.entry is not None or args.from_date is not None or args.to_date is not None:
            ap.error("--check takes only a file path (and --project); flags come from the document's generated_with")
        return _run_check(ap, root, cfg, args.check)

    if not args.type:
        ap.error("the following arguments are required: type (or pass --check FILE)")

    if args.title is not None and not args.title.strip():
        ap.error("title cannot be empty")
    if args.title is not None and ("/" in args.title or pc.BACKSLASH in args.title or ".." in args.title):
        ap.error("title cannot contain '/', '\\' or '..'")
    if args.title is not None and (c := pc.bad_title_chars(args.title)):
        ap.error(f"title cannot contain {c!r} (control characters and ` $ ; & | < > are not allowed)")

    code, doc_text, filled, i18n, period = _build_doc(ap, root, cfg, args)
    if code != 0:
        return code

    info = cfg.get("doc_types", {}).get(args.type, {})
    eff_title = args.title
    if eff_title is None and info.get("entry") and args.entry:
        eff_title = f"{info.get('title', args.type)} {args.entry.strip()}"
    rel_path = pc.doc_rel_path(cfg, args.type, period, args.as_of, title=eff_title, subproject=args.subproject)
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
