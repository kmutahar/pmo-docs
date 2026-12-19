"""Generators for the config- and register-backed Planning management plans."""
import os
from pathlib import Path

import pmo_common as pc
from _gen_common import Ctx, Filled, generator


def _doc_rel_links(ctx: Ctx, doc_type: str) -> list[str]:
    """Relative Markdown links to existing documents of `doc_type`, or plain text when none exist."""
    docs_dir = ctx.root / ctx.cfg["paths"]["documents"]
    found = []
    if docs_dir.is_dir():
        for p in sorted(docs_dir.rglob("*.md")):
            try:
                fm, _ = pc.split_front_matter(pc.read(p))
            except Exception:
                continue
            if isinstance(fm, dict) and fm.get("type") == doc_type and fm.get("translation_of") is None:
                rel = os.path.relpath(p, docs_dir).replace("\\", "/")
                found.append(f"[{p.stem}]({rel})")
    if found:
        return found
    return [f"`{doc_type}`"]


def _records_used(ctx: Ctx, registers: tuple[str, ...], related_docs: tuple[str, ...]) -> str:
    """Bullet list of registers, their rendered views (linked when present) and related docs."""
    docs_dir = ctx.root / ctx.cfg["paths"]["documents"]
    reg_dir = ctx.cfg["paths"]["registers"].rstrip("/")
    views_dir = ctx.root / ctx.cfg["paths"]["views"]
    regs_cfg = ctx.cfg.get("registers") or {}
    lines = []
    for name in registers:
        rc = regs_cfg.get(name) or {}
        reg_file = rc.get("file", f"{name}.yaml")
        view_file = rc.get("view", f"{name}.md")
        reg_path = f"{reg_dir}/{reg_file}"
        view_abs = views_dir / view_file
        view_rel = os.path.relpath(view_abs, docs_dir).replace("\\", "/")
        if view_abs.exists():
            lines.append(f"- `{reg_path}` ([`{view_rel}`]({view_rel}))")
        else:
            lines.append(f"- `{reg_path}` (`{view_rel}`)")
    for dt in related_docs:
        for item in _doc_rel_links(ctx, dt):
            lines.append(f"- {item}")
    return "\n".join(lines)


def _vocab_list(ctx: Ctx, vocab_name: str) -> str:
    """Comma-joined effective config values for `vocab.<vocab_name>` (localized when a strings file exists)."""
    vals = (ctx.cfg.get("vocab") or {}).get(vocab_name) or []
    if not vals:
        return ctx.t("not set")
    return ", ".join(ctx.enum(vocab_name, v) for v in vals)


def _exchange_rates_text(ctx: Ctx) -> str:
    rates = (ctx.cfg.get("project") or {}).get("exchange_rates") or {}
    if not isinstance(rates, dict) or not rates:
        return ctx.t("none")
    return ", ".join(f"{pc.inline(k)}: {ctx.num(rates[k])}" for k in sorted(rates))


@generator("risk-management-plan")
def gen_risk_management_plan(ctx: Ctx) -> Filled:
    return Filled(
        values={},
        sections={
            "Records used": _records_used(ctx, ("risks",), ("project-plan",)),
            "Probability and impact levels": "\n".join([
                f"- {ctx.t('**Probability and impact levels (`vocab.risk_level`):**')} {_vocab_list(ctx, 'risk_level')}",
                f"- {ctx.t('**Risk statuses (`vocab.risk_status`):**')} {_vocab_list(ctx, 'risk_status')}",
                f"- {ctx.t('**Rating rule:**')} {{{{rating rule}}}}",
            ]),
        },
        slots={},
    )


@generator("schedule-management-plan")
def gen_schedule_management_plan(ctx: Ctx) -> Filled:
    proj = ctx.cfg.get("project") or {}
    week_start = proj.get("week_start")
    days = proj.get("rag_amber_milestone_days")
    return Filled(
        values={},
        sections={
            "Records used": _records_used(ctx, ("milestones", "dependencies"), ("roadmap",)),
            "Units": "\n".join([
                f"- {ctx.t('**Week start (`project.week_start`):**')} {pc.inline(week_start) if week_start else ctx.t('not set')}",
                f"- {ctx.t('**Scheduling units:**')} {{{{units}}}}",
            ]),
            "Milestone warning window": "\n".join([
                f"- {ctx.t('**Warning window (`project.rag_amber_milestone_days`):**')} {ctx.num(days) if days is not None else ctx.t('not set')}",
                f"- {ctx.t('**Rule:**')} {{{{warning rule}}}}",
            ]),
        },
        slots={},
    )


@generator("cost-management-plan")
def gen_cost_management_plan(ctx: Ctx) -> Filled:
    proj = ctx.cfg.get("project") or {}
    currency = proj.get("currency")
    pct = proj.get("rag_amber_budget_over_percent")
    pct_text = f"{ctx.num(pct)}%" if pct is not None else ctx.t("not set")
    return Filled(
        values={},
        sections={
            "Records used": _records_used(ctx, ("budget",), ("budget-report",)),
            "Categories": f"- {ctx.t('**Budget categories (`vocab.budget_category`):**')} {_vocab_list(ctx, 'budget_category')}",
            "Currency": "\n".join([
                f"- {ctx.t('**Project currency (`project.currency`):**')} {pc.inline(currency) if currency else ctx.t('not set')}",
                f"- {ctx.t('**Exchange rates (`project.exchange_rates`):**')} {_exchange_rates_text(ctx)}",
            ]),
            "Over-budget limit": "\n".join([
                f"- {ctx.t('**Amber limit (`project.rag_amber_budget_over_percent`):**')} {pct_text}",
                f"- {ctx.t('**Rule:**')} {{{{over budget rule}}}}",
            ]),
        },
        slots={},
    )


@generator("communications-management-plan")
def gen_communications_management_plan(ctx: Ctx) -> Filled:
    proj = ctx.cfg.get("project") or {}
    week_start = proj.get("week_start")
    channels = []
    seen = set()
    for st in ctx.data.get("stakeholders", []):
        ch = pc.inline(st.get("channel"))
        if ch and ch.casefold() not in seen:
            seen.add(ch.casefold())
            channels.append(ch)
    channels_body = "\n".join(f"- {ch}" for ch in channels) if channels else "- {{channel}}"
    return Filled(
        values={},
        sections={
            "Records used": _records_used(ctx, ("stakeholders", "roster"), ("stakeholder-plan",)),
            "Report rhythm": "\n".join([
                f"- {ctx.t('**Week start (`project.week_start`):**')} {pc.inline(week_start) if week_start else ctx.t('not set')}",
                f"- {ctx.t('**Reports:**')} {{{{report rhythm}}}}",
            ]),
            "Channels": channels_body,
        },
        slots={},
    )


@generator("change-management-plan")
def gen_change_management_plan(ctx: Ctx) -> Filled:
    return Filled(
        values={},
        sections={
            "Records used": _records_used(ctx, ("changes",), ("change-request",)),
            "Change steps": "\n".join([
                f"- {ctx.t('**Change statuses (`vocab.change_status`):**')} {_vocab_list(ctx, 'change_status')}",
                f"- {ctx.t('**Steps:**')} {{{{change steps}}}}",
            ]),
        },
        slots={},
    )
