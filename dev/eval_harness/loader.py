"""Read eval cases and build the throwaway workspace a case runs in."""
import hashlib
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills/pmo-docs/scripts/_vendor"))
import yaml  # noqa: E402  (vendored)

SKILL_IN_WORKSPACE = ".agents/skills/pmo-docs"
PROMPT_KEYS = {"max_turns", "timeout_seconds", "allowed_tools", "tags"}
# keys per grader type, besides type, weight and arm; an unknown one is an error so suite drift is loud
GRADER_KEYS = {
    "tool_used": {"tool", "input_match", "min", "max"},
    "tool_order": {"before", "after"},
    "file_exists": {"path", "exists"},
    "llm": {"focus"},
}


@dataclass
class Grader:
    name: str
    type: str
    spec: dict
    rubric: str  # the body of the file; only llm graders use it
    weight: float = 1


@dataclass
class Case:
    name: str
    dir: Path
    prompt: str
    max_turns: int
    timeout_seconds: int
    allowed_tools: list
    tags: list
    scaffold: Path | None
    graders: list


def front_matter(path: Path):
    """(front matter map, body) of a Markdown file that starts with a --- block."""
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        raise ValueError(f"{path}: no front matter")
    data = yaml.safe_load(parts[1])
    if not isinstance(data, dict):
        raise ValueError(f"{path}: front matter is not a map")
    return data, parts[2].strip()


def load_grader(path: Path) -> Grader:
    spec, rubric = front_matter(path)
    kind = spec.get("type")
    if kind not in GRADER_KEYS:
        raise ValueError(f"{path}: unknown grader type {kind!r}")
    unknown = set(spec) - GRADER_KEYS[kind] - {"type", "weight", "arm"}
    if unknown:
        raise ValueError(f"{path}: unknown key(s) {sorted(unknown)}")
    return Grader(path.stem, kind, spec, rubric, spec.get("weight", 1))


def load_case(folder: Path) -> Case:
    meta, prompt = front_matter(folder / "prompt.md")
    unknown = set(meta) - PROMPT_KEYS
    if unknown:
        raise ValueError(f"{folder / 'prompt.md'}: unknown key(s) {sorted(unknown)}")
    scaffold = None
    case_yaml = folder / "case.yaml"  # a case without one runs in an empty folder
    if case_yaml.is_file():
        context = (yaml.safe_load(case_yaml.read_text(encoding="utf-8")) or {}).get("context") or {}
        if context.get("scaffold_script"):
            scaffold = folder / context["scaffold_script"]
    graders = [load_grader(p) for p in sorted((folder / "graders").glob("*.md"))]
    if not graders:
        raise ValueError(f"{folder}: no graders")
    return Case(folder.name, folder, prompt, meta["max_turns"], meta["timeout_seconds"],
                meta["allowed_tools"], meta["tags"], scaffold, graders)


def load_cases(evals: Path = REPO / "evals", names=None) -> list:
    found = sorted(p.parent for p in evals.glob("*/prompt.md"))
    if names:
        missing = set(names) - {p.name for p in found}
        if missing:
            raise ValueError(f"no case: {', '.join(sorted(missing))}")
        found = [p for p in found if p.name in names]
    return [load_case(p) for p in found]


def make_workspace(case: Case, dest: Path, repo: Path = REPO):
    """Scaffold the case into the empty folder `dest`, add a clean copy of the skill, and return the child environment."""
    dest = Path(dest).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError(f"{dest}: not empty")
    if case.scaffold:
        subprocess.run(["bash", str(case.scaffold)], cwd=dest, check=True, capture_output=True, timeout=120)
    skill = dest / SKILL_IN_WORKSPACE
    shutil.copytree(repo / "skills/pmo-docs", skill, ignore=shutil.ignore_patterns("__pycache__"))
    return {**os.environ, "CLAUDE_SKILL_DIR": str(skill), "PYTHONDONTWRITEBYTECODE": "1"}


def snapshot(workspace: Path) -> dict:
    """{relative path: (sha256, text or None for binary)} of the project files, without .git/ and the skill copy."""
    out = {}
    for p in sorted(Path(workspace).rglob("*")):
        rel = p.relative_to(workspace).as_posix()
        if rel.startswith((".git/", SKILL_IN_WORKSPACE + "/")) or "__pycache__" in rel or p.is_symlink() or not p.is_file():
            continue
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        out[rel] = (hashlib.sha256(raw).hexdigest(), text)
    return out
