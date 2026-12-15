"""Shared types, registry, template filler and helpers for scripts/generate.py."""
import datetime
import re
from dataclasses import dataclass, field
from pathlib import Path

import pmo_common as pc

GENERATORS = {}


def generator(doc_type):
    """Decorator that registers fn(ctx) -> Filled."""
    def decorator(fn):
        GENERATORS[doc_type] = fn
        return fn
    return decorator


@dataclass
class Ctx:
    root: Path
    cfg: dict
    doc_type: str
    period: str
    window: tuple[datetime.date, datetime.date] | None
    as_of: datetime.date
    data: dict[str, list[dict]]
    names: dict[str, str]
    tasks: tuple = ()  # --task ids (work-order only)
    milestone: str | None = None  # --milestone id (stage-plan and gate-review only)


@dataclass
class Filled:
    values: dict[str, str]      # placeholder -> text, applied to front matter and the text before the first '## '
    sections: dict[str, str]    # exact '## ' heading text -> new body (without the heading line)
    slots: dict[str, str]       # exact '## {{...}}' slot heading text -> the generated '## ...' blocks that replace the slot
    notes: list[str] = field(default_factory=list)  # printed to stderr as 'note: ...' for the agent to put in Open questions
    extra: dict[str, str] = field(default_factory=dict)  # '## ' heading text -> a '## ...' block inserted before it; skipped when the template has no such heading
    optional: set[str] = field(default_factory=set)  # section headings skipped, with a note, when an older template override lacks them


class MissingSection(Exception):
    pass


def majority_month(window) -> str:
    """YYYY-MM holding at least 4 of the window's 7 days (its 4th day), so a week lands in one month whatever the week start."""
    return (window[0] + datetime.timedelta(days=3)).strftime("%Y-%m")


def percent(done, total) -> str:
    """Share done as text: one decimal below 10% (2.8), whole numbers from 10% up, 0 for no tasks or none done."""
    p = round(100 * done / total, 1) if total and done else 0
    return f"{p:.1f}" if 0 < p < 10 else f"{p:.0f}"


def task_sort_key_for(cfg):
    """Sort key: priority (vocab.priority_order first, unknown last), then due date (unset last), then id number."""
    order = cfg.get("vocab", {}).get("priority_order") or []

    def key(t):
        p, d = t.get("priority"), str(t.get("due") or "")
        return ((p not in order, order.index(p) if p in order else 0, str(p)), not d, d, id_number(t.get("id")))
    return key


def id_number(v):
    s = str(v or "")
    if "-" in s:
        part = s.rsplit("-", 1)[-1]
        m = re.match(r"^[0-9]+", part)
        if m:
            return int(m.group(0))
    return 0


def partition_tasks_by_team(tasks, teams_reg):
    """(teams in order, {team id: [tasks]}, tasks without a known team). A task's team matches a team id or heading, ignoring case."""
    def team_key(tm):
        o = tm.get("order")
        return (o if type(o) in (int, float) else 999, id_number(tm.get("id")))
    teams_sorted = sorted(teams_reg, key=team_key)
    team_tasks = {tm.get("id"): [] for tm in teams_sorted}
    no_team_tasks = []
    for t in tasks:
        raw_team = str(t.get("team") or "").strip().lower()
        tm = next((tm for tm in teams_sorted if raw_team and raw_team in (str(tm.get("id") or "").lower(), str(tm.get("heading") or "").lower())), None)
        (team_tasks[tm.get("id")] if tm else no_team_tasks).append(t)
    return teams_sorted, team_tasks, no_team_tasks


def format_id_list(val):
    if not val:
        return "none"
    if isinstance(val, (list, tuple)):
        items = [str(x) for x in val if x]
    else:
        items = [str(val)]
    if not items:
        return "none"
    return ", ".join(f"`{pc.inline(x)}`" for x in items)


def period_tasks(ctx: Ctx) -> tuple[list[dict], list[str]]:
    """Tasks belonging to the period, and notes for tasks without period/due."""
    window_month = majority_month(ctx.window) if ctx.window else ctx.period
    all_tasks = ctx.data.get("tasks", [])
    matching = []
    unassigned = []
    for t in all_tasks:
        p = t.get("period")
        due = t.get("due")
        if p:
            if p == window_month:
                matching.append(t)
        elif due:
            d = pc.to_date(due)
            if ctx.window and d and ctx.window[0] <= d <= ctx.window[1]:
                matching.append(t)
        elif (dn := pc.to_date(t.get("done_on"))) and ctx.window:
            if ctx.window[0] <= dn <= ctx.window[1]:
                matching.append(t)
        else:
            unassigned.append(t)

    notes = []
    if unassigned:
        count = len(unassigned)
        sample = [str(t.get("id")) for t in unassigned[:10]]
        more = f", and {count - 10} more" if count > 10 else ""
        notes.append(f"{count} tasks have no period or due date: {', '.join(sample)}{more}")
    return matching, notes


def period_milestones(ctx: Ctx) -> list[dict]:
    """Milestones belonging to the period: its month, or a due date inside the window."""
    window_month = majority_month(ctx.window)
    out = []
    for m in ctx.data.get("milestones", []):
        d = pc.to_date(m.get("due"))
        if (m.get("period") == window_month) if m.get("period") else (d and ctx.window[0] <= d <= ctx.window[1]):
            out.append(m)
    return sorted(out, key=lambda m: (not m.get("due"), str(m.get("due") or ""), id_number(m.get("id"))))


def extract_comments(text: str) -> str:
    """Extract all HTML comment blocks from text, joined by newlines."""
    comments = re.findall(r"<!--.*?-->", text, flags=re.S)
    return "\n\n".join(c.strip() for c in comments)


def fill(template_text: str, filled: Filled) -> str:
    """Apply a Filled to a template. Raises MissingSection(heading) for a section or slot not in the template."""
    m = pc.FRONT_MATTER.match(template_text)
    if not m:
        fm_text = ""
        body = template_text
    else:
        fm_text = m.group(1) or ""
        body = template_text[m.end():]

    # One line per value: a newline in a name must not end the front matter or open a heading
    values = {k: " ".join(str(v).split()) for k, v in filled.values.items()}

    # Replace placeholders in front matter text
    for k, v in values.items():
        fv = str(v).replace("\\", "\\\\").replace('"', '\\"')  # the templates put values in double quotes
        fm_text = fm_text.replace(f"{{{{{k}}}}}", fv)
    if "date" in filled.values:
        fm_text = re.sub(r"^last_updated:.*$", f'last_updated: "{filled.values["date"]}"', fm_text, flags=re.M)

    # Split body into blocks at lines starting with '## '
    lines = body.splitlines()
    sec_indices = [i for i, line in enumerate(lines) if line.startswith("## ")]

    if not sec_indices:
        preamble = "\n".join(lines)
        blocks = []
    else:
        preamble = "\n".join(lines[:sec_indices[0]])
        blocks = []
        for idx, start in enumerate(sec_indices):
            end = sec_indices[idx + 1] if idx + 1 < len(sec_indices) else len(lines)
            blocks.append(lines[start:end])

    # Replace placeholders in preamble text
    for k, v in values.items():
        preamble = preamble.replace(f"{{{{{k}}}}}", pc.inline(v))

    seen_sections = set()
    seen_slots = set()
    out_blocks = []

    for block_lines in blocks:
        heading_line = block_lines[0]
        heading_title = heading_line[3:].strip()
        block_text = "\n".join(block_lines)
        old_body = "\n".join(block_lines[1:])

        if heading_title in filled.extra:
            out_blocks.append(filled.extra[heading_title])

        # Check slots first
        slot_key = None
        if heading_title in filled.slots:
            slot_key = heading_title
        elif heading_line in filled.slots:
            slot_key = heading_line

        if slot_key is not None:
            seen_slots.add(slot_key)
            slot_comments = extract_comments(block_text)
            replacement = filled.slots[slot_key].strip()
            if replacement:
                if slot_comments:
                    out_blocks.append(f"{slot_comments}\n\n{replacement}")
                else:
                    out_blocks.append(replacement)
            continue

        # Check sections
        sec_key = None
        if heading_title in filled.sections:
            sec_key = heading_title
        elif heading_line in filled.sections:
            sec_key = heading_line

        if sec_key is not None:
            seen_sections.add(sec_key)
            comments = extract_comments(old_body)
            new_body = filled.sections[sec_key].strip()
            parts = [heading_line]
            if comments:
                parts.append(comments)
            if new_body:
                parts.append(new_body)
            out_blocks.append("\n\n".join(parts))
            continue

        # Untouched section: copy byte for byte, except an empty Open questions list (SKILL.md: write `- None`)
        if heading_title == "Open questions":
            block_text = block_text.replace("- {{question}}", "- None")
        out_blocks.append(block_text.rstrip("\n"))

    for k in filled.sections:
        if k not in seen_sections and k in filled.optional:
            filled.notes.append(f"the template has no `## {k}` section; copy it from the default template to get it")
        elif k not in seen_sections:
            raise MissingSection(k)
    for k in filled.slots:
        if k not in seen_slots:
            raise MissingSection(k)

    parts = []
    if fm_text:
        parts.append(f"---\n{fm_text.strip()}\n---")
    if preamble.strip():
        parts.append(preamble.strip())
    parts.extend(b for b in out_blocks if b)

    return "\n\n".join(parts).rstrip("\n") + "\n"


def code_list(ids):
    return ", ".join(f"`{x}`" for x in ids) or "none"


BUDGET_COLUMNS = ("medium", "approved", "actual", "committed")


def _total(values):
    """Sum of the numbers present; None for no numbers (a missing amount is never 0)."""
    vals = [v for v in values if v is not None]
    return sum(vals) if vals else None


def _shown(v):
    return "" if v is None else pc.fmt_amount(v)


def _budget_amounts(row, cfg):
    """(baseline, approved, actual, committed, forecast, variance) in the project currency; None when unknown."""
    base, appr, act, comm = (pc.in_project_currency(row, f, cfg) for f in BUDGET_COLUMNS)
    forecast = _total([act, comm])
    variance = forecast - appr if forecast is not None and appr is not None else None
    return base, appr, act, comm, forecast, variance


def _window_months(start: datetime.date, end: datetime.date) -> list[str]:
    """Ordered list of YYYY-MM strings overlapping [start, end] inclusive."""
    months = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        months.append(f"{y:04d}-{m:02d}")
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1
    return months


def _owner_slugs(val) -> list[str]:
    """Extract non-empty owner slugs or strings from a single value or list."""
    if val is None or val == "" or val == []:
        return []
    items = val if isinstance(val, list) else [val]
    return [str(x).strip() for x in items if x is not None and str(x).strip()]


STAGE_TYPES = ("stage-plan", "gate-review")  # doc types that take --milestone, --from and --to
MAX_STAGE_MONTHS = 120  # a longer window is a mistyped year


def resolve_stage_window(data, milestone_id, from_date, to_date, doc_type="stage-plan"):
    """((start, end), error_message) for a stage window (stage-plan, gate-review)."""
    if milestone_id is not None:
        ms = next((m for m in data.get("milestones", []) if m.get("id") == milestone_id), None)
        if ms is None:
            return None, f"unknown milestone {milestone_id!r}"
        start = from_date if from_date is not None else pc.to_date(ms.get("start"))
        end = to_date if to_date is not None else pc.to_date(ms.get("due"))
        if start is None:
            return None, f"milestone {milestone_id} has no start date; pass --from YYYY-MM-DD"
        if end is None:
            return None, f"milestone {milestone_id} has no due date; pass --to YYYY-MM-DD"
        due = pc.to_date(ms.get("due"))
        if due is not None and start <= end and not start <= due <= end:
            return None, f"milestone {milestone_id} is due {due}, outside the stage {start} to {end}"
    else:
        if from_date is None or to_date is None:
            return None, f"{doc_type} needs a window: pass --from YYYY-MM-DD --to YYYY-MM-DD, or --milestone ID"
        start, end = from_date, to_date
    if start > end:
        return None, f"stage start {start} is after end {end}"
    if (months := (end.year - start.year) * 12 + end.month - start.month + 1) > MAX_STAGE_MONTHS:
        return None, f"the stage {start} to {end} covers {months} months (at most {MAX_STAGE_MONTHS}): check the years"
    return (start, end), None


def _end_milestone_label(ctx: Ctx) -> str:
    if not ctx.milestone:
        return "not set"
    ms = next((m for m in ctx.data.get("milestones", []) if m.get("id") == ctx.milestone), None)
    return f"`{ctx.milestone}` {pc.inline(ms.get('title') or 'not recorded') if ms else 'not recorded'}"


def _open_entries(ctx: Ctx, register: str) -> list[dict]:
    closed = set(pc.statuses(ctx.cfg, register, "closed"))
    return sorted((e for e in ctx.data.get(register, []) if e.get("status") not in closed), key=lambda e: id_number(e.get("id")))


def _id_cell(e) -> str:
    return f"`{e.get('id')}`" if e.get("id") else "not set"


def _risk_issue_tables(ctx: Ctx) -> dict[str, str]:
    """The 'Open risks' and 'Open issues' sections shared by gate-review and exception-report."""
    risks = [[_id_cell(r), r.get("title") or "not recorded", r.get("probability") or "not set", r.get("impact") or "not set",
              pc.person(r.get("owner"), ctx.names), r.get("status") or "not recorded"] for r in _open_entries(ctx, "risks")]
    issues = [[_id_cell(i), i.get("title") or "not recorded", i.get("severity") or "not set",
               pc.person(i.get("owner"), ctx.names), i.get("status") or "not recorded"] for i in _open_entries(ctx, "issues")]
    return {
        "Open risks": pc.md_table(["ID", "Risk", "Probability", "Impact", "Owner", "Status"], risks).strip(),
        "Open issues": pc.md_table(["ID", "Issue", "Severity", "Owner", "Status"], issues).strip(),
    }


def _budget_totals(ctx: Ctx, lines: list[dict]) -> list[list[str]]:
    """Rows [measure, amount] for approved, actual, committed and forecast over the budget lines; 'not provided' when no line has the figure."""
    currency = (ctx.cfg.get("project") or {}).get("currency")
    amounts = [_budget_amounts(b, ctx.cfg) for b in lines]
    show = lambda v: "not provided" if v is None else _shown(v) + (f" {currency}" if currency else "")  # noqa: E731
    return [[name, show(_total(a[i] for a in amounts))] for name, i in (("Budget approved", 1), ("Budget actual", 2), ("Budget committed", 3), ("Budget forecast", 4))]
