"""Grade one run and write the result in the shape `claude plugin eval` uses, so dev/eval-sync can read it.

As in `claude plugin eval`: a run passes only when every grader passes, and its score is the weighted share that did.
"""
import json
import re
from pathlib import Path


def _matches(events, tool, pattern=None):
    """Events of a tool whose input, as JSON, matches the pattern."""
    return [e for e in events if e.tool == tool and (not pattern or re.search(pattern, json.dumps(e.input, ensure_ascii=False)))]


def _tool_used(spec, trace, workspace):
    n = len(_matches(trace.events, spec["tool"], spec.get("input_match")))
    low, high = spec.get("min", 1), spec.get("max")
    return n >= low and (high is None or n <= high), f"{spec['tool']} matched {n} time(s), wanted min {low} max {high}"


def _tool_order(spec, trace, workspace):
    """Both happen, and the first `before` call comes before the first `after` call."""
    first = {}
    for key in ("before", "after"):
        hits = _matches(trace.events, spec[key]["tool"], spec[key].get("input_match"))
        first[key] = hits[0].order if hits else None
    passed = None not in first.values() and first["before"] < first["after"]
    return passed, f"first before at {first['before']}, first after at {first['after']}"


def _file_exists(spec, trace, workspace):
    found, want = (Path(workspace) / spec["path"]).exists(), spec.get("exists", True)
    return found == want, f"{spec['path']}: {'found' if found else 'not found'}"


def _llm(grader, trace, workspace, judge, votes):
    """`judge(rubric, text)` returns True or False."""
    result = {"judgeVotes": []}
    focus = grader.spec.get("focus")
    if isinstance(focus, dict) and focus.get("source") == "file":
        path = Path(workspace) / focus["path"]
        if not path.is_file():
            return False, f"file not found: {focus['path']}", result
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        text = trace.last_message
    result["evidence"] = text
    if judge is None:
        return False, "judge call failed: no judge", result
    try:
        result["judgeVotes"] = [bool(judge(grader.rubric, text)) for _ in range(votes)]
    except Exception as e:  # any judge failure means "not graded", which eval-sync reads from this text
        return False, f"judge call failed: {e}", result
    words = " ".join("PASS" if v else "FAIL" for v in result["judgeVotes"])
    return sum(result["judgeVotes"]) * 2 > votes, f"judge votes: {words}", result


CHECKS = {"tool_used": _tool_used, "tool_order": _tool_order, "file_exists": _file_exists}


def grade(grader, trace, workspace, judge=None, votes=1) -> dict:
    extra = {}
    if grader.type == "llm":
        passed, why, extra = _llm(grader, trace, workspace, judge, votes)
    else:
        passed, why = CHECKS[grader.type](grader.spec, trace, workspace)
    return {"name": grader.name, "passed": passed, "weight": grader.weight, "explanation": why,
            "withOnly": grader.spec.get("arm") == "with-only", "scored": True, **extra}


def run_result(case, trace, workspace, ask_judge=None, votes=1, **meta) -> dict:
    """One entry of cases[0].arms.with[]. A run that errored is not graded. `meta`: agent, model, judge, judgeModel, startedAt."""
    graders = [] if trace.error else [grade(g, trace, workspace, ask_judge, votes) for g in case.graders]
    total = sum(g["weight"] for g in graders)
    return {"score": sum(g["weight"] for g in graders if g["passed"]) / total if total else 0,
            "passed": bool(graders) and all(g["passed"] for g in graders),
            "turns": trace.turns, "costUsd": trace.cost_usd, "durationSeconds": trace.duration_s,
            "error": trace.error, "errorKind": trace.error_kind, **meta, "graders": graders}


def write_result(case, runs: list, out_dir) -> None:
    """aggregate-result.json and report.md in the case's result folder."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = {"schemaVersion": "1.0", "costUsd": sum(r["costUsd"] for r in runs),
            "cases": [{"name": case.name, "arms": {"with": runs}}]}
    (out / "aggregate-result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [f"# {case.name}\n"]
    for i, r in enumerate(runs, 1):
        state = f"error: {r['error']}" if r["error"] else "passed" if r["passed"] else "failed"
        lines.append(f"## Run {i}: {state} (score {r['score']:.2f})\n")
        lines += [f"- {'PASS' if g['passed'] else 'FAIL'} `{g['name']}`: {g['explanation']}" for g in r["graders"]]
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
