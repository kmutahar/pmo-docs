"""Claude Code (`claude -p`) as agent and judge, with file tools only.

`--restricted` ignores the user's, project and local settings (and their hooks) and keeps the file tools inside
the workspace; CLAUDE.md files and auto memory are turned off by environment. The skill loads from the workspace
copy with `--plugin-dir`. A Skill event only counts when the agent called Skill for pmo-docs.
"""
import json
import os
import re
import subprocess
import tempfile

from .. import trace as tr
from .agy import JUDGE, verdict

DEFAULT_MODEL = "sonnet"
TOOLS = ("Read", "Write", "Edit", "Glob", "Grep", "Skill")
ISOLATION = {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def check_model(model: str) -> str:
    if not re.fullmatch(r"[\w.\-\[\]]+", model or "") or model.startswith("-"):
        raise ValueError(f"claude model {model!r} is not valid: use an alias such as sonnet or a full model name")
    return model


def command(prompt: str, model: str, tools=TOOLS, plugin=None) -> list:
    names = ",".join(tools)
    cmd = ["claude", "-p", prompt, "--model", check_model(model), "--output-format", "stream-json", "--verbose",
           "--restricted", "--strict-mcp-config", "--no-session-persistence", "--permission-mode", "dontAsk",
           "--tools", names]
    if names:
        cmd += ["--allowedTools", names]
    return cmd + (["--plugin-dir", str(plugin)] if plugin else ["--disable-slash-commands"])


def parse(stdout: str, tools=TOOLS, plugin=None):
    """(RunTrace, problems) from stream-json output. A problem means the run must not be graded."""
    trace, problems, init, result = tr.RunTrace(), [], None, None
    for line in stdout.splitlines():
        try:
            data = json.loads(line)
        except ValueError:
            continue
        kind = data.get("type")
        if kind == "system" and data.get("subtype") == "init":
            init = data
        elif kind == "result":
            result = data
        elif kind == "assistant":
            for block in (data.get("message") or {}).get("content") or []:
                if block.get("type") == "tool_use":
                    name, params = block.get("name"), block.get("input") or {}
                    if name == "Skill" and not str(params.get("skill", "")).startswith("pmo-docs"):
                        name = "OtherSkill"  # the built-in skills must not satisfy a skill-fired grader
                    trace.events.append(tr.TraceEvent(name, params))
    if init is None:
        problems.append("no init event in the output")
    else:  # prove the isolation held
        extra = sorted(set(init.get("tools") or []) - set(tools))
        if extra:
            problems.append(f"tools that are not allowed were available: {', '.join(extra)}")
        if init.get("mcp_servers"):
            problems.append("MCP servers were loaded")
        if plugin and "pmo-docs" not in [p.get("name") for p in init.get("plugins") or []]:
            problems.append("the skill did not load")
    if result is None:
        problems.append("no result in the output")
        return trace, problems
    trace.last_message = result.get("result") or ""
    trace.turns = result.get("num_turns") or 0
    trace.cost_usd = result.get("total_cost_usd") or 0.0
    trace.duration_s = round((result.get("duration_ms") or 0) / 1000, 1)
    if result.get("is_error") or result.get("subtype") != "success":
        problems.append(f"{result.get('subtype')}: {trace.last_message[:200]}".rstrip(": "))
    elif not trace.last_message.strip():
        problems.append("empty answer")
    return trace, problems


def _run(prompt, cwd, env, model, timeout, tools=TOOLS, plugin=None):
    p = subprocess.run(command(prompt, model, tools, plugin), cwd=cwd, env={**env, **ISOLATION},
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout + 30)
    return (p, *parse(p.stdout, tools, plugin))


def run(prompt: str, workspace, env: dict, model: str, timeout: int):
    try:
        p, trace, problems = _run(prompt, workspace, env, model, timeout, plugin=env.get("CLAUDE_SKILL_DIR"))
    except subprocess.TimeoutExpired:
        return tr.RunTrace(error="timed out", error_kind="timeout"), "", ""
    if p.returncode or problems:
        trace.error = "; ".join(problems + ([f"exit {p.returncode}: {p.stderr.strip()[:300]}"] if p.returncode else []))
        trace.error_kind = tr.classify_error(f"{p.stderr}\n{trace.error}")
    trace.events = tr.normalise(trace.events)
    return trace, p.stdout, p.stderr


def judge(rubric: str, text: str, model: str = DEFAULT_MODEL, timeout: int = 300) -> bool:
    with tempfile.TemporaryDirectory() as empty:
        p, trace, problems = _run(JUDGE.format(rubric=rubric, text=text), empty, dict(os.environ), model, timeout, tools=())
    passed = verdict(trace.last_message)
    if p.returncode or problems or passed is None:
        raise RuntimeError("; ".join(problems) or p.stderr.strip()[:300] or f"no PASS or FAIL: {trace.last_message[:80]!r}")
    return passed
