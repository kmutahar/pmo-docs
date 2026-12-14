"""Tests for the claude and openai-compat adapters, with a fake `claude` and a local HTTP stub. Run from the repo root: python3 -m unittest tests.test_eval_adapters"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "dev"))
from eval_harness import trace as tr  # noqa: E402
from eval_harness.agents import claude_cli, openai_compat  # noqa: E402

# Acts like `claude -p --output-format stream-json`. FAKE_MODE picks the failure.
FAKE = '''#!/usr/bin/env python3
import json, os, sys
mode = os.environ.get("FAKE_MODE", "")
args = sys.argv
def say(**kw): print(json.dumps(kw))
def call(name, **inp): say(type="assistant", message={"content": [{"type": "tool_use", "name": name, "input": inp}]})
assert os.environ["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] == "1"
tools = [t for t in args[args.index("--tools") + 1].split(",") if t]
plugins = [{"name": "pmo-docs"}] if "--plugin-dir" in args and mode != "no-skill" else []
say(type="system", subtype="init", tools=tools + (["Bash"] if mode == "bash" else []), mcp_servers=[], plugins=plugins)
prompt = args[args.index("-p") + 1]
if "PASS or FAIL" in prompt:
    answer = "FAIL" if "make-me-fail" in prompt else "PASS"
else:
    answer = "done"
    call("Skill", skill="pmo-docs:pmo-docs")
    os.makedirs("pmo/documents", exist_ok=True)
    path = os.path.abspath("pmo/documents/2026-03 - Overdue report.md")
    with open(path, "w") as f:
        f.write("the report text")
    call("Write", file_path=path, content="the report text")
if mode == "quota":
    say(type="result", subtype="success", is_error=True, result="You've hit your session limit")
    sys.exit(1)
say(type="result", subtype="success", is_error=False, result=answer, num_turns=3, total_cost_usd=0.01, duration_ms=2000)
'''


class Claude(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        patch = mock.patch.dict(os.environ, {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"})
        patch.start()
        self.addCleanup(patch.stop)

    def run_agent(self, mode=""):
        ws = self.d / f"ws{mode}"
        ws.mkdir()
        env = {**os.environ, "FAKE_MODE": mode, "CLAUDE_SKILL_DIR": str(ws / ".agents/skills/pmo-docs")}
        return claude_cli.run("do it", ws, env, claude_cli.DEFAULT_MODEL, 30)[0]

    def test_command_is_isolated_and_has_no_shell(self):
        cmd = claude_cli.command("p", "sonnet", plugin="/x")
        for flag in ("--restricted", "--strict-mcp-config", "--no-session-persistence", "--plugin-dir"):
            self.assertIn(flag, cmd)
        self.assertNotIn("Bash", cmd[cmd.index("--tools") + 1])
        for bad in ("", "-x", "a b"):
            with self.assertRaises(ValueError):
                claude_cli.check_model(bad)

    def test_tool_calls_become_events(self):
        trace = self.run_agent()
        self.assertEqual((trace.error, trace.last_message, trace.turns), (None, "done", 3))
        self.assertEqual([e.tool for e in trace.events], ["Skill", "Write"])

    def test_another_skill_does_not_count(self):
        lines = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "dataviz"}}]}}]
        trace, _ = claude_cli.parse("\n".join(json.dumps(x) for x in lines))
        self.assertEqual([e.tool for e in trace.events], ["OtherSkill"])

    def test_runs_that_must_not_be_graded(self):
        self.assertIn("not allowed were available: Bash", self.run_agent("bash").error)
        self.assertIn("skill did not load", self.run_agent("no-skill").error)
        self.assertEqual(self.run_agent("quota").error_kind, "quota")

    def test_judge(self):
        self.assertTrue(claude_cli.judge("rubric", "answer"))
        self.assertFalse(claude_cli.judge("rubric", "make-me-fail"))


class OpenAICompat(unittest.TestCase):
    KEY = "test-key-1234"

    def setUp(self):
        self.seen, test = [], self
        self.status, self.answer = 200, "<think>FAIL?</think>PASS"

        class Stub(BaseHTTPRequestHandler):
            def do_POST(self):
                test.seen.append((self.path, self.headers.get("Authorization")))
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(test.status)
                if test.status == 302:
                    self.send_header("Location", "/elsewhere")
                self.end_headers()
                self.wfile.write(json.dumps({"choices": [{"message": {"content": test.answer}}]}).encode())

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_address[1]}/v1"
        patch = mock.patch.dict(os.environ, {"EVAL_JUDGE_URL": self.url, "EVAL_JUDGE_API_KEY": self.KEY, "no_proxy": "*"})
        patch.start()
        self.addCleanup(patch.stop)

    def test_judge_sends_the_key_and_reads_the_verdict(self):
        self.assertTrue(openai_compat.judge("rubric", "answer", "m"))
        self.assertEqual(self.seen, [("/v1/chat/completions", f"Bearer {self.KEY}")])

    def test_errors_hold_no_url_or_key_and_redirects_are_not_followed(self):
        for self.status, words in ((429, "rate limit"), (302, "HTTP 302")):
            with self.assertRaises(RuntimeError) as c:
                openai_compat.judge("rubric", "answer", "m")
            self.assertIn(words, str(c.exception))
            self.assertNotIn(self.KEY, str(c.exception))
            self.assertNotIn(self.url, str(c.exception))
        self.assertEqual(len(self.seen), 2)
        self.assertEqual(tr.classify_error("openai-compat: HTTP 429 (rate limit)"), "quota")

    def test_hybrid_run_writes_a_result_without_the_key(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        fake = d / "bin/claude"
        fake.parent.mkdir()
        fake.write_text(FAKE, encoding="utf-8")
        fake.chmod(0o755)
        env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"}
        p = subprocess.run([sys.executable, str(ROOT / "dev/run-evals-multi"), "--agent", "claude", "--judge", "openai-compat",
                            "--judge-model", "m", "--judge-votes", "1", "--case", "overdue-report-as-of", "--out", str(d / "out")],
                           capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for f in (d / "out").rglob("*"):
            if f.is_file():
                self.assertNotIn(self.KEY, f.read_text(encoding="utf-8", errors="replace"), f)

    def test_usage_errors_exit_2(self):
        base = [sys.executable, str(ROOT / "dev/run-evals-multi"), "--agent", "codex", "--judge", "openai-compat"]
        for extra, env in (([], os.environ), (["--judge-model", "m"], {**os.environ, "EVAL_JUDGE_URL": ""})):
            p = subprocess.run(base + extra, capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(p.returncode, 2, p.stderr)
        p = subprocess.run([sys.executable, str(ROOT / "dev/run-evals-multi"), "--agent", "openai-compat"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 2, p.stderr)


if __name__ == "__main__":
    unittest.main()
