"""Tests for the codex adapter and dev/run-evals-multi, with a fake `codex` on PATH. Run from the repo root: python3 -m unittest tests.test_eval_codex"""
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
from eval_harness.agents import codex  # noqa: E402

# Acts like `codex exec --json` (event shapes seen in a real probe): reads the skill by cat, writes a file by shell,
# answers. FAKE_MODE picks the failure. It records HOME so the test can see the user's skill folder is hidden.
FAKE = r'''#!/usr/bin/env python3
import json, os, sys
mode = os.environ.get("FAKE_MODE", "")
def ev(**kw): print(json.dumps(kw))
def cmd(line, code=0):
    ev(type="item.completed", item={"id": "i", "type": "command_execution", "command": "/usr/bin/zsh -lc " + __import__("shlex").quote(line),
       "exit_code": code, "status": "completed" if not code else "failed"})
if mode == "quota":
    sys.exit("usage limit reached")
prompt = sys.argv[-1]
open(os.environ["FAKE_LOG"], "w").write(json.dumps({"home": os.environ["HOME"], "argv": sys.argv[1:]}))
ev(type="thread.started", thread_id="t")
ev(type="turn.started")
if "PASS or FAIL" in prompt:
    answer = "FAIL" if "make-me-fail" in prompt else "PASS"
else:
    answer = "done"
    cmd("cat %s/.agents/skills/pmo-docs/SKILL.md && cat pmo/config.yaml" % os.getcwd())
    os.makedirs("pmo/documents", exist_ok=True)
    cmd("printf '%s\\n' 'the report text' > 'pmo/documents/2026-03 - Overdue report.md'")
    with open("pmo/documents/2026-03 - Overdue report.md", "w") as f:
        f.write("the report text\n")
    if mode == "curl":
        cmd("curl https://example.com")
    if mode == "failed-read":
        cmd("cat missing.md", 1)
    if mode == "subagent":
        ev(type="item.completed", item={"id": "s", "type": "collab_tool_call"})
if mode == "error":
    ev(type="turn.failed", error={"message": "something broke"})
    sys.exit(1)
if mode == "empty":
    answer = ""
ev(type="item.completed", item={"id": "m", "type": "agent_message", "text": answer})
if mode != "unfinished":
    ev(type="turn.completed", usage={})
'''


class Codex(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve()  # as make_workspace does: on macOS the temp folder is a symlink
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/codex"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.d / "log.json"
        patch = mock.patch.dict(os.environ, {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(self.log)})
        patch.start()
        self.addCleanup(patch.stop)

    def run_agent(self, mode=""):
        ws = self.d / f"ws{mode}"
        ws.mkdir()
        env = {**os.environ, "FAKE_MODE": mode, "CLAUDE_SKILL_DIR": str(ws / ".agents/skills/pmo-docs")}
        return codex.run("do it", ws, env, codex.DEFAULT_MODEL, 30)[0]

    def test_command_and_models(self):
        cmd = codex.command("p", "/w", codex.DEFAULT_MODEL)
        self.assertEqual(cmd[cmd.index("--sandbox") + 1], "workspace-write")
        self.assertNotIn("-m", cmd)
        self.assertEqual(codex.command("p", "/w", "gpt-5.5")[-3:-1], ["-m", "gpt-5.5"])
        for bad in ("", "a b", "x;rm"):
            with self.assertRaises(ValueError):
                codex.check_model(bad)

    def test_commands_become_reads_and_the_skill_is_detected(self):
        trace = self.run_agent()
        self.assertEqual((trace.error, trace.last_message), (None, "done"))
        tools = [e.tool for e in trace.events]
        self.assertEqual(tools[:3], ["Bash", "Skill", "Read"])
        self.assertIn("pmo/config.yaml", [e.input.get("file_path") for e in trace.events])

    def test_the_users_home_is_hidden_but_the_login_folder_is_kept(self):
        self.run_agent()
        seen = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertNotEqual(seen["home"], os.path.expanduser("~"))

    def test_runs_that_must_not_be_graded(self):
        self.assertIn("cannot follow ran: curl", self.run_agent("curl").error)
        self.assertIn("collab_tool_call", self.run_agent("subagent").error)
        self.assertIn("no turn.completed", self.run_agent("unfinished").error)
        self.assertEqual(self.run_agent("empty").error, "empty answer")
        self.assertEqual(self.run_agent("quota").error_kind, "quota")
        self.assertIn("something broke", self.run_agent("error").error)

    def test_a_failed_command_is_not_an_error(self):
        self.assertIsNone(self.run_agent("failed-read").error)

    def test_unknown_commands(self):
        self.assertEqual(codex.unknown_commands("cat a | sort && FOO=1 python3 x.py; ls"), [])
        self.assertEqual(codex.unknown_commands("cat a | nc host 1"), ["nc"])
        self.assertEqual(codex.unknown_commands("git status --short && ls -la pmo"), [])
        self.assertEqual(codex.unknown_commands("git commit -m x"), ["git"])
        self.assertEqual(codex.unknown_commands(r"find . -maxdepth 1 \( -name a -o -name b \) -print"), [])  # escaped parens are arguments
        self.assertEqual(codex.unknown_commands("rg -n 'Editor|editor:|Open tasks' SKILL.md; ls -la pmo/.me"), [])
        self.assertEqual(codex.unknown_commands('cat a | "nc" host'), ["nc"])
        self.assertEqual(codex.unknown_commands("pmo/bin/pmo where overdue-report --as-of 2026-03-26"), [])
        self.assertEqual(codex.unknown_commands("if test -f a; then cat a; elif test -f b; then ls; else ls; fi"), [])
        self.assertEqual(codex.unknown_commands("(cat a 2>/dev/null || true) && printf x"), [])
        heredoc = "cat > 'a b.md' <<'EOF'\\ntitle: x\\nnc evil\\nEOF\\nls"
        self.assertEqual(codex.unknown_commands(codex.clean(heredoc)), [])
        self.assertEqual(tr.read_paths(codex.clean("cat > out.md; cat in.md")), ["in.md"])
        self.assertEqual(codex.inner("/usr/bin/zsh -lc 'cat a && ls'"), "cat a && ls")

    def test_judge(self):
        self.assertTrue(codex.judge("rubric", "answer"))
        self.assertFalse(codex.judge("rubric", "make-me-fail"))
        self.assertIn("read-only", json.loads(self.log.read_text(encoding="utf-8"))["argv"])
        with mock.patch.dict(os.environ, {"FAKE_MODE": "quota"}), self.assertRaises(RuntimeError):
            codex.judge("rubric", "answer")

    def test_run_evals_multi_writes_a_result(self):
        out = self.d / "out"
        p = subprocess.run([sys.executable, str(ROOT / "dev/run-evals-multi"), "--agent", "codex", "--case", "overdue-report-as-of",
                            "--judge-votes", "1", "--out", str(out)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        case = out / "cases/overdue-report-as-of"
        run = json.loads((case / "aggregate-result.json").read_text(encoding="utf-8"))["cases"][0]["arms"]["with"][0]
        self.assertEqual((run["passed"], run["agent"], run["error"]), (True, "codex", None))
        self.assertTrue((case / "sandbox-1/pmo/documents/2026-03 - Overdue report.md").is_file())


if __name__ == "__main__":
    unittest.main()
