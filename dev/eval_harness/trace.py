"""One shape for what an agent did, whichever CLI ran it.

Adapters give tool calls with Claude's names and input keys (Skill, Read, Write, Edit, Bash;
file_path, content, old_string, new_string, command), so the graders match every agent alike.
"""
import difflib
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TraceEvent:
    tool: str
    input: dict
    order: int = 0


@dataclass
class RunTrace:
    events: list = field(default_factory=list)
    last_message: str = ""
    turns: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    error: str | None = None
    error_kind: str | None = None


# first match wins
ERROR_PATTERNS = (
    ("quota", r"usage limit|session limit|hit your [\w ]*limit|5-hour limit|weekly limit|rate.?limit|quota|\b429\b|resource.?exhausted"),
    ("auth", r"oauth|not logged in|unauthori[sz]ed|invalid api key|\b401\b|\b403\b"),
    ("denied", r"denied_actions|permission denied|auto-denied"),
    ("timeout", r"timed? ?out|deadline exceeded"),
)


def classify_error(text: str, returncode: int = 1):
    """quota, auth, denied, timeout or error; None for a clean exit with no known message.
    Pass the CLI's own error output, not the agent's answer, which may use these words."""
    for kind, pattern in ERROR_PATTERNS:
        if re.search(pattern, text or "", re.I):
            return kind
    return "error" if returncode else None


READERS = {"cat", "head", "tail", "sed", "nl", "less", "more", "grep", "rg", "awk"}


def read_paths(command: str) -> list:
    """File-like arguments of reading commands in a shell line.
    shortcut: no shell parsing beyond pipes and && ;, add cases when a real trace shows a missed read."""
    paths = []
    for part in re.split(r"\|\||&&|[|;\n]", command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if words and Path(words[0]).name in READERS:
            paths += [w for w in words[1:] if not w.startswith("-") and ("/" in w or "." in w)]
    return paths


def normalise(events: list, skill_dir=None) -> list:
    """Add the Read events hidden in shell commands, then a Skill event when the agent only read the skill's files."""
    out = []
    for e in events:
        out.append(e)
        if e.tool == "Bash":
            out += [TraceEvent("Read", {"file_path": p}) for p in read_paths(e.input.get("command", ""))]
    if skill_dir and not any(e.tool == "Skill" for e in out):
        # only the workspace copy: a copy installed for the user is another version
        roots = "|".join(re.escape(str(r)) for r in (skill_dir, ".agents/skills/pmo-docs", "./.agents/skills/pmo-docs"))
        wanted = re.compile(rf"^({roots})/(SKILL\.md|references/.+\.md)$")
        for i, e in enumerate(out):
            if e.tool == "Read" and wanted.search(str(e.input.get("file_path", ""))):
                out.insert(i, TraceEvent("Skill", {"skill": "pmo-docs"}))
                break
    return number(out)


def number(events: list) -> list:
    for i, e in enumerate(events):
        e.order = i
    return events


def add_file_changes(events: list, before: dict, after: dict, workspace) -> list:
    """Make Write and Edit events complete. `before` and `after` are loader.snapshot() results.
    A call that names a file but not its text (agy) gets the text from the snapshots, so content checks still work;
    a file changed with no call at all (scripts, patches) gets an event of its own, after the explicit ones."""
    root = Path(workspace).resolve()

    def resolve(name):
        p = Path(name)
        return str(p.resolve() if p.is_absolute() else (root / p).resolve())

    changes = {}
    for rel in sorted(set(before) | set(after)):
        old, new = before.get(rel), after.get(rel)
        if old and new and old[0] == new[0]:
            continue
        a, b = ((old or (None, ""))[1] or "").splitlines(), ((new or (None, ""))[1] or "").splitlines()
        diff = list(difflib.ndiff(a, b))
        changes[resolve(rel)] = (old is None, (new or (None, ""))[1] or "",
                                 "\n".join(x[2:] for x in diff if x.startswith("- ")),
                                 "\n".join(x[2:] for x in diff if x.startswith("+ ")))
    covered = set()
    for e in events:
        if e.tool not in ("Write", "Edit") or not e.input.get("file_path"):
            continue
        path = resolve(e.input["file_path"])
        covered.add(path)
        _, text, removed, added = changes.get(path, (False, "", "", ""))
        if e.tool == "Write":
            e.input.setdefault("content", text or (after.get(Path(path).relative_to(root).as_posix(), (None, ""))[1] if Path(path).is_relative_to(root) else "") or "")
        else:
            e.input.setdefault("old_string", removed)
            e.input.setdefault("new_string", added)
    extra = []
    for path, (created, text, removed, added) in changes.items():
        if path in covered:
            continue
        if created:
            extra.append(TraceEvent("Write", {"file_path": path, "content": text}))
        else:
            extra.append(TraceEvent("Edit", {"file_path": path, "old_string": removed, "new_string": added}))
    return number(events + extra)
