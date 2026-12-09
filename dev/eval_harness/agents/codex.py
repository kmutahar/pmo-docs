"""OpenAI Codex CLI (`codex exec --json`) as agent and judge.

Codex has no file tools: it reads and writes by shell commands, so the shell stays on, limited to the workspace by
`--sandbox workspace-write` (it can still read outside it). Reads are taken from the command text and writes from the
before/after file snapshot (trace.normalise, trace.add_file_changes). HOME points at an empty folder so a skill
copy installed for the user is not found; CODEX_HOME keeps the login.
"""
import json
import os
import re
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

from .. import trace as tr
from .agy import JUDGE

DEFAULT_MODEL = "default"  # Codex's own default; no -m flag
# first words of commands the trace can follow; others mean a read or a side effect it cannot see
KNOWN = tr.READERS | {"ls", "find", "sort", "uniq", "wc", "test", "[", "printf", "echo", "pwd", "cd", "mkdir", "cp", "mv",
                      "rm", "touch", "tr", "cut", "diff", "date", "stat", "basename", "dirname", "tee", "jq", "true",
                      "export", "set", "python", "python3", "bash", "sh", "for", "do", "done", "if", "then", "elif", "else", "fi", "while", "until", "case", "esac", "in", "select"}
# git subcommands that only report state (no file content the trace would need to count as a read)
GIT_READ_ONLY = {"status", "log", "diff", "branch", "rev-parse", "ls-files"}
# item types that may appear; file_change is covered by the file snapshot
HARMLESS = {"agent_message", "command_execution", "reasoning", "file_change", "web_search"}


def check_model(model: str) -> str:
    if not re.fullmatch(r"[\w.\-]+", model or ""):
        raise ValueError(f"codex model {model!r} is not valid: use default or a model name such as gpt-5.5")
    return model


def command(prompt: str, workspace, model: str, sandbox: str = "workspace-write") -> list:
    flags = ["-m", check_model(model)] if model != DEFAULT_MODEL else []
    return ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
            "--sandbox", sandbox, "--cd", str(workspace), *flags, prompt]


def inner(cmd: str) -> str:
    """The shell line inside `/usr/bin/zsh -lc '...'`."""
    try:
        words = shlex.split(cmd)
    except ValueError:
        return cmd
    return words[-1] if len(words) >= 3 and words[-2] in ("-lc", "-c") else cmd


def clean(line: str) -> str:
    """The commands only: no heredoc text, no redirections (their target is not a file that was read)."""
    line = re.sub(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", "", line, flags=re.S | re.M)
    return re.sub(r"\d*>>?&?\s*('[^']*'|\"[^\"]*\"|[^\s;|&)]+)", "", line)


def split_commands(line: str) -> list:
    """Split on | ; & newlines and brackets, but not inside quotes (an rg pattern may hold a `|`)."""
    parts, cur, quote = [], "", ""
    for i, ch in enumerate(line):
        if quote:
            cur += ch
            if ch == quote and (quote == "'" or line[i - 1] != "\\"):
                quote = ""
        elif ch in "'\"":
            quote, cur = ch, cur + ch
        elif ch in "|;&\n(){}" and line[i - 1:i] != "\\":  # an escaped paren (find \( ... \)) is an argument
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + [cur]


def unknown_commands(line: str) -> list:
    out = []
    for part in split_commands(line):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        while words and re.match(r"\w+=", words[0]):  # VAR=value prefix
            words.pop(0)
        if words[:1] == ["git"] and words[1:2] and words[1] in GIT_READ_ONLY:
            continue
        if words and words[0].removeprefix("./") == "pmo/bin/pmo":  # the project's launcher; writes show in the snapshot
            continue
        if words and Path(words[0]).name not in KNOWN:
            out.append(words[0])
    return out


def parse(stdout: str):
    """(RunTrace, problems) from `codex exec --json` output. A problem means the run must not be graded."""
    trace, problems, done = tr.RunTrace(), [], False
    for line in stdout.splitlines():
        try:
            data = json.loads(line)
        except ValueError:
            continue
        kind = data.get("type")
        if kind in ("error", "turn.failed"):
            problems.append(json.dumps(data)[:300])
        elif kind == "turn.completed":
            done = True
        elif kind == "item.completed":
            item = data.get("item") or {}
            if item.get("type") == "agent_message":
                trace.turns += 1
                trace.last_message = item.get("text") or ""
            elif item.get("type") == "command_execution":
                line = clean(inner(item.get("command") or ""))
                trace.events.append(tr.TraceEvent("Bash", {"command": line}))
                problems += [f"a command the trace cannot follow ran: {c}" for c in unknown_commands(line)]
            elif item.get("type") == "collab_tool_call" and item.get("tool") == "wait" and not item.get("receiver_thread_ids"):
                pass  # seen in a real run: a wait with no other agent to wait for
            elif item.get("type") not in HARMLESS:
                problems.append(f"an item that is not allowed ran: {item.get('type')}")
    if not done:
        problems.append("no turn.completed in the output")
    elif not trace.last_message.strip():
        problems.append("empty answer")
    return trace, problems


def _run(prompt, workspace, env, model, timeout, sandbox="workspace-write"):
    with tempfile.TemporaryDirectory(prefix="pmo-eval-home-") as home:
        real = env.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")
        child = {**env, "HOME": home, "CODEX_HOME": real}
        started = time.monotonic()
        p = subprocess.run(command(prompt, workspace, model, sandbox), cwd=workspace, env=child, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout + 30)
    trace, problems = parse(p.stdout)
    trace.duration_s = round(time.monotonic() - started, 1)
    return p, trace, problems


def run(prompt: str, workspace, env: dict, model: str, timeout: int):
    try:
        p, trace, problems = _run(prompt, workspace, env, model, timeout)
    except subprocess.TimeoutExpired:
        return tr.RunTrace(error="timed out", error_kind="timeout"), "", ""
    if p.returncode or problems:
        trace.error = "; ".join(problems + ([f"exit {p.returncode}: {p.stderr.strip()[:300]}"] if p.returncode else []))
        trace.error_kind = tr.classify_error(f"{p.stderr}\n{trace.error}")
    trace.events = tr.normalise(trace.events, skill_dir=env.get("CLAUDE_SKILL_DIR"))
    return trace, p.stdout, p.stderr


def judge(rubric: str, text: str, model: str = DEFAULT_MODEL, timeout: int = 300) -> bool:
    with tempfile.TemporaryDirectory() as empty:
        p, trace, problems = _run(JUDGE.format(rubric=rubric, text=text), empty, os.environ, model, timeout, "read-only")
    words = trace.last_message.split()
    verdict = words[0].strip("*.:`").upper() if words else ""
    problems = [x for x in problems if not x.startswith("a command the trace")]  # the judge reads nothing it must report
    if p.returncode or problems or verdict not in ("PASS", "FAIL"):
        raise RuntimeError("; ".join(problems) or p.stderr.strip()[:300] or f"no PASS or FAIL: {trace.last_message[:80]!r}")
    return verdict == "PASS"
