"""Tests for the agy adapter and dev/run-evals-multi, with a fake `agy` on PATH. Run from the repo root: python3 -m unittest tests.test_eval_agy"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "dev"))
from eval_harness import trace as tr  # noqa: E402
from eval_harness.agents import agy  # noqa: E402

# Acts like `agy -p --output-format stream-json`: reads the skill, writes one file, answers. FAKE_MODE picks the failure.
FAKE = '''#!/usr/bin/env python3
import json, os, sys
mode = os.environ.get("FAKE_MODE", "")
def step(**kw): print(json.dumps({"event": "step_update", "step_update": {"state": "DONE", **kw}}))
def tool(name, **info): step(step_type="tool", tool_name=name, tool_info=info)
if mode == "quota":
    sys.exit("RESOURCE_EXHAUSTED: quota exceeded")
prompt = sys.argv[sys.argv.index("-p") + 1]
if "PASS or FAIL" in prompt:
    answer = "FAIL" if "make-me-fail" in prompt else "PASS"
else:
    answer = "done"
    tool("read_file", parameters={"Path": os.path.join(os.getcwd(), ".agents/skills/pmo-docs/SKILL.md")})
    os.makedirs("pmo/documents", exist_ok=True)
    with open("pmo/documents/2026-03 - Overdue report.md", "w") as f:
        f.write("the report text")
    tool("write_file", parameters={"Path": os.path.abspath("pmo/documents/2026-03 - Overdue report.md")})
    if mode == "command":
        tool("run_command", parameters={"CommandLine": "touch x"}, output="ok")
    if mode == "refused":
        tool("run_command", parameters={"CommandLine": "cat .env"}, error={"message": "denied"})
    if mode == "notebook":
        tool("notebook_execution", parameters={}, output="ok")
    if mode == "subagent":
        step(step_type="subagent", tool_name="invoke_subagent")
if mode == "empty":
    answer = ""
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer, "duration_seconds": 2}}))
'''


class Agy(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve()  # as make_workspace does: on macOS the temp folder is a symlink
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/agy"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        patch = mock.patch.dict(os.environ, {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"})
        patch.start()
        self.addCleanup(patch.stop)

    def run_agent(self, mode=""):
        ws = self.d / f"ws{mode}"
        ws.mkdir()
        return agy.run("do it", ws, {**os.environ, "FAKE_MODE": mode, "CLAUDE_SKILL_DIR": str(ws / ".agents/skills/pmo-docs")}, agy.DEFAULT_MODEL, 30)[0]

    def test_models_and_command(self):
        for ok in ("gemini-4-hydrogen-low", "gemini-4-neon-xhigh", "gemini-3.8-flash"):
            self.assertEqual(agy.check_model(ok), ok)
        for bad in ("gemini-4-argon-high", "claude-sonnet-5-5-high", "gemini-pro-orchestrator", ""):
            with self.assertRaises(ValueError):
                agy.check_model(bad)
        cmd = agy.command("p", agy.DEFAULT_MODEL, 5)
        deny = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"]
        self.assertIn("command(*)", deny)
        self.assertIn("invoke_subagent(*)", deny)  # a subagent's reads are not in the trace
        self.assertNotIn("--dangerously-skip-permissions", cmd)

    def test_tool_calls_become_events_and_the_skill_is_detected(self):
        trace = self.run_agent()
        self.assertEqual((trace.error, trace.last_message), (None, "done"))
        self.assertEqual([e.tool for e in trace.events], ["Skill", "Read", "Write"])

    def test_runs_that_must_not_be_graded(self):
        self.assertIn("not allowed ran: run_command", self.run_agent("command").error)
        self.assertIn("not allowed ran: notebook_execution", self.run_agent("notebook").error)
        self.assertIn("subagent", self.run_agent("subagent").error)
        self.assertEqual(self.run_agent("empty").error_kind, "denied")
        self.assertEqual(self.run_agent("quota").error_kind, "quota")

    def test_a_refused_command_is_not_an_error_and_reads_nothing(self):
        trace = self.run_agent("refused")
        self.assertIsNone(trace.error)
        self.assertFalse([e for e in trace.events if e.input.get("file_path") == ".env"])

    def test_a_call_without_text_gets_it_from_the_files(self):
        events = [tr.TraceEvent("Write", {"file_path": "a.txt"}), tr.TraceEvent("Edit", {"file_path": "b.txt"})]
        tr.add_file_changes(events, {"b.txt": ("1", "old")}, {"a.txt": ("2", "secret-1"), "b.txt": ("3", "secret-2")}, self.d)
        self.assertEqual((events[0].input["content"], events[1].input["new_string"]), ("secret-1", "secret-2"))

    def test_judge(self):
        self.assertTrue(agy.judge("rubric", "answer"))
        self.assertFalse(agy.judge("rubric", "make-me-fail"))
        with mock.patch.dict(os.environ, {"FAKE_MODE": "quota"}), self.assertRaises(RuntimeError):
            agy.judge("rubric", "answer")

    def test_run_evals_multi_writes_a_result(self):
        out = self.d / "out"
        p = subprocess.run([sys.executable, str(ROOT / "dev/run-evals-multi"), "--agent", "agy", "--case", "overdue-report-as-of",
                            "--judge-votes", "1", "--out", str(out)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        case = out / "cases/overdue-report-as-of"
        run = json.loads((case / "aggregate-result.json").read_text(encoding="utf-8"))["cases"][0]["arms"]["with"][0]
        self.assertEqual((run["passed"], run["agent"], run["error"]), (True, "agy", None))
        self.assertTrue((case / "sandbox-1/pmo/documents/2026-03 - Overdue report.md").is_file())
        self.assertIn("total: 1/1 passed", (out / "summary.log").read_text(encoding="utf-8"))

    def test_usage_errors_exit_2(self):
        for args in (["--agent", "agy", "--model", "gemini-4-argon-high"], ["--agent", "agy", "--case", "no-such-case"]):
            p = subprocess.run([sys.executable, str(ROOT / "dev/run-evals-multi"), *args], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 2, p.stderr)


if __name__ == "__main__":
    unittest.main()
