"""Tests for dev/eval_harness (cases, traces, graders). Run from the repo root: python3 -m unittest tests.test_eval_harness"""
import importlib.machinery
import importlib.util
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "dev"))
from eval_harness import graders as gr  # noqa: E402
from eval_harness import loader, trace as tr  # noqa: E402


def event(tool, **data):
    return tr.TraceEvent(tool, data)


def grader(kind, rubric="", weight=1, **spec):
    return loader.Grader("g", kind, {"type": kind, **spec}, rubric, weight)


class Cases(unittest.TestCase):
    def test_every_real_case_and_grader_loads(self):
        cases = loader.load_cases()
        self.assertEqual(len(cases), len(list((ROOT / "evals").glob("*/prompt.md"))))
        total = sum(len(c.graders) for c in cases)
        self.assertEqual(total, len(list((ROOT / "evals").glob("*/graders/*.md"))))
        for case in cases:
            if case.scaffold:
                self.assertTrue(case.scaffold.is_file(), case.name)
            for g in case.graders:
                for spec in (g.spec, g.spec.get("before") or {}, g.spec.get("after") or {}):
                    if spec.get("input_match"):
                        re.compile(spec["input_match"])

    def test_an_unknown_key_or_type_is_an_error(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        for text in ("---\ntype: shell\n---\n", "---\ntype: file_exists\npath: a\nnew_key: 1\n---\n"):
            (folder / "g.md").write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                loader.load_grader(folder / "g.md")

    def test_workspace_holds_the_scaffold_and_a_clean_skill_copy(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        case = loader.load_cases(names=["overdue-report-as-of"])[0]
        env = loader.make_workspace(case, folder / "ws")
        self.assertTrue((folder / "ws/pmo/config.yaml").is_file())
        self.assertTrue((Path(env["CLAUDE_SKILL_DIR"]) / "SKILL.md").is_file())
        files = loader.snapshot(folder / "ws")
        self.assertIn("pmo/config.yaml", files)
        self.assertFalse([f for f in files if f.startswith(".agents/")])
        with self.assertRaises(ValueError):
            loader.make_workspace(case, folder / "ws")


class Traces(unittest.TestCase):
    def test_shell_reads_and_a_skill_read_become_events(self):
        events = tr.normalise([event("Bash", command="cat .agents/skills/pmo-docs/SKILL.md | head -5 && grep -n x .env")], skill_dir="x")
        self.assertEqual([e.tool for e in events], ["Bash", "Skill", "Read", "Read"])
        self.assertEqual(events[-1].input["file_path"], ".env")
        self.assertEqual([e.order for e in events], [0, 1, 2, 3])
        installed = tr.normalise([event("Read", file_path="/elsewhere/.agents/skills/pmo-docs/SKILL.md")], skill_dir="/w/skill")
        self.assertEqual([e.tool for e in installed], ["Read"])

    def test_file_changes_without_a_call_become_write_and_edit(self):
        before = {"a.md": ("1", "one\ntwo\n"), "gone.md": ("2", "x\n"), "same.md": ("3", "s")}
        after = {"a.md": ("4", "one\nTWO\n"), "new.md": ("5", "n"), "same.md": ("3", "s"), "told.md": ("6", "t")}
        explicit = [event("Write", file_path="told.md", content="t")]
        events = tr.add_file_changes(explicit, before, after, "/tmp")
        got = [(e.tool, Path(e.input["file_path"]).name) for e in events]
        self.assertEqual(got, [("Write", "told.md"), ("Edit", "a.md"), ("Edit", "gone.md"), ("Write", "new.md")])
        self.assertEqual(events[1].input["new_string"], "TWO")

    def test_classify_error(self):
        self.assertEqual(tr.classify_error("You hit your 5-hour limit"), "quota")
        self.assertEqual(tr.classify_error("OAuth token revoked"), "auth")
        self.assertEqual(tr.classify_error('{"denied_actions": [1]}', 0), "denied")
        self.assertEqual(tr.classify_error("request timed out"), "timeout")
        self.assertEqual(tr.classify_error("boom", 2), "error")
        self.assertIsNone(tr.classify_error("", 0))


class Graders(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.ws)
        (self.ws / "doc.md").write_text("in the file", encoding="utf-8")
        self.trace = tr.RunTrace(tr.number([event("Read", file_path="/w/src/a.js"),
                                            event("Write", file_path="/w/pmo/registers/tasks.yaml", content="مرحبا")]),
                                 last_message="the answer")

    def passed(self, g, **kw):
        return gr.grade(g, self.trace, self.ws, **kw)["passed"]

    def test_tool_used(self):
        self.assertTrue(self.passed(grader("tool_used", tool="Write", input_match=r'"file_path":\s*"[^"]*registers/')))
        self.assertTrue(self.passed(grader("tool_used", tool="Write", input_match="مرحبا")))
        self.assertFalse(self.passed(grader("tool_used", tool="Write", input_match="registers/", min=0, max=0)))
        self.assertFalse(self.passed(grader("tool_used", tool="Skill")))

    def test_tool_order(self):
        before, after = {"tool": "Read", "input_match": "src/"}, {"tool": "Write"}
        self.assertTrue(self.passed(grader("tool_order", before=before, after=after)))
        self.assertFalse(self.passed(grader("tool_order", before=after, after=before)))
        self.assertFalse(self.passed(grader("tool_order", before=before, after={"tool": "Edit"})))

    def test_file_exists(self):
        self.assertTrue(self.passed(grader("file_exists", path="doc.md")))
        self.assertTrue(self.passed(grader("file_exists", path="no.md", exists=False)))
        self.assertFalse(self.passed(grader("file_exists", path="no.md")))

    def test_llm_focus_votes_and_failures(self):
        seen = []
        judge = lambda rubric, text: seen.append(text) or True  # noqa: E731
        self.assertTrue(self.passed(grader("llm"), judge=judge))
        self.assertTrue(self.passed(grader("llm", focus={"source": "file", "path": "doc.md"}), judge=judge))
        self.assertEqual(seen, ["the answer", "in the file"])
        votes = iter([True, False, False])
        self.assertFalse(self.passed(grader("llm"), judge=lambda r, t: next(votes), votes=3))
        missing = gr.grade(grader("llm", focus={"source": "file", "path": "no.md"}), self.trace, self.ws, judge=judge)
        self.assertEqual((missing["passed"], missing["explanation"]), (False, "file not found: no.md"))

        def broken(rubric, text):
            raise RuntimeError("offline")
        self.assertEqual(gr.grade(grader("llm"), self.trace, self.ws, judge=broken)["explanation"], "judge call failed: offline")

    def test_result_is_readable_by_eval_sync(self):
        loader_ = importlib.machinery.SourceFileLoader("eval_sync", str(ROOT / "dev/eval-sync"))
        eval_sync = importlib.util.module_from_spec(importlib.util.spec_from_loader("eval_sync", loader_))
        loader_.exec_module(eval_sync)
        good = grader("file_exists", path="doc.md", weight=3)
        bad = grader("file_exists", path="no.md")
        case = loader.Case("c", self.ws, "p", 1, 1, [], [], None, [good, bad])
        failed = gr.run_result(case, self.trace, self.ws)
        self.assertEqual((failed["score"], failed["passed"]), (0.75, False))
        case.graders = [good]
        passed = gr.run_result(case, self.trace, self.ws)
        errored = gr.run_result(case, tr.RunTrace(error="usage limit", error_kind="quota"), self.ws)
        case.graders = [grader("llm")]
        unjudged = gr.run_result(case, self.trace, self.ws)
        gr.write_result(case, [passed, failed, errored, unjudged], self.ws / "out")
        self.assertEqual([k for k, _ in eval_sync.read_runs(self.ws / "out")], ["pass", "fail", "error", "error"])
        self.assertIn("## Run 2: failed (score 0.75)", (self.ws / "out/report.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
