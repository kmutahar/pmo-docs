"""Tests for dev/eval_harness, adapters, dev/run-evals and dev/run-evals-multi. Run from the repo root: python3 -m unittest tests.test_evals"""
import importlib.machinery
import importlib.util
import json
import os
import re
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
from eval_harness import graders as gr  # noqa: E402
from eval_harness import loader, trace as tr  # noqa: E402
from eval_harness.agents import agy, claude_cli, codex, openai_compat  # noqa: E402

# Acts like `claude -p --output-format stream-json`. FAKE_MODE picks the failure.
FAKE_CLAUDE = '''#!/usr/bin/env python3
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

# Acts like `agy -p --output-format stream-json`: reads the skill, writes one file, answers. FAKE_MODE picks the failure.
FAKE_AGY = '''#!/usr/bin/env python3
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

# Acts like `codex exec --json` (event shapes seen in a real probe): reads the skill by cat, writes a file by shell,
# answers. FAKE_MODE picks the failure. It records HOME so the test can see the user's skill folder is hidden.
FAKE_CODEX = r'''#!/usr/bin/env python3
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

# Fakes `claude plugin eval`: records its arguments, leaves a sealed kept sandbox in $TMPDIR like the real CLI,
# prints the CLI's log lines, and fails the case named done-needs-qa.
FAKE_RUN_EVALS = r"""#!/usr/bin/env bash
set -euo pipefail
case=""; outdir=""; args=("$@")
while [ $# -gt 0 ]; do
  case "$1" in --case) case="$2"; shift 2 ;; --output-dir) outdir="$2"; shift 2 ;; *) shift ;; esac
done
printf '%s\n' "${args[@]}" > "$outdir/args.txt"
pwd > "$outdir/cwd.txt"
k="$(mktemp -d "$TMPDIR/claude-eval-XXXXXX")"
mkdir -p "$k/out" "$k/sealed/proj/cwd"; echo '{}' > "$k/out/trace.jsonl"; echo draft > "$k/sealed/proj/cwd/file.md"
chmod 000 "$k/sealed/proj" "$k/sealed"; chmod 500 "$k"
if [ "$case" != "${FAKE_NO_KEPT_CASE:-}" ]; then
  echo "  kept temp: $k"
fi
if [ "$case" = "${FAKE_ABORT_CASE:-}" ]; then
  default_abort_json='{"partialReason": "cost_ceiling"}'
  printf '%s\n' "${FAKE_ABORT_JSON:-$default_abort_json}" > "$outdir/aggregate-result.json"
  echo "    ✓ skill-fired (weight 1): Skill called 1x"
  echo "✓ $case  score 1.00  (1 run)  \$0.10"
  exit "${FAKE_ABORT_RC:-2}"
fi
echo '{"cases": []}' > "$outdir/aggregate-result.json"
if [ "$case" = done-needs-qa ]; then
  echo "    ✗ asks-for-qa (weight 2): judge votes: FAIL FAIL FAIL"
  echo "✗ $case  score 0.60  (1 run)  \$0.20"; exit 1
fi
echo "    ✓ skill-fired (weight 1): Skill called 1x"
echo "✓ $case  score 1.00  (1 run)  \$0.10"
"""


def event(tool, **data):
    return tr.TraceEvent(tool, data)


def grader(kind, rubric="", weight=1, **spec):
    return loader.Grader("g", kind, {"type": kind, **spec}, rubric, weight)


class Claude(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/claude"
        fake.parent.mkdir()
        fake.write_text(FAKE_CLAUDE, encoding="utf-8")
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
        fake.write_text(FAKE_CLAUDE, encoding="utf-8")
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


class Agy(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve()  # as make_workspace does: on macOS the temp folder is a symlink
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/agy"
        fake.parent.mkdir()
        fake.write_text(FAKE_AGY, encoding="utf-8")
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


class Codex(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve()  # as make_workspace does: on macOS the temp folder is a symlink
        self.addCleanup(shutil.rmtree, self.d)
        fake = self.d / "bin/codex"
        fake.parent.mkdir()
        fake.write_text(FAKE_CODEX, encoding="utf-8")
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


class RunEvals(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(self._cleanup)
        (self.tmp / "bin").mkdir()
        (self.tmp / "t").mkdir()
        fake = self.tmp / "bin/claude"
        fake.write_text(FAKE_RUN_EVALS, encoding="utf-8")
        fake.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{self.tmp / 'bin'}:{os.environ['PATH']}", TMPDIR=str(self.tmp / "t"),
                        HOME=str(self.tmp / "home"))

    def _cleanup(self):
        subprocess.run(["chmod", "-R", "u+rwX", str(self.tmp)], check=False)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_evals(self, *args, extra_env=None):
        env = self.env if extra_env is None else {**self.env, **extra_env}
        return subprocess.run(["bash", str(ROOT / "dev/run-evals"), *args], env=env,
                              capture_output=True, text=True, timeout=120)

    def test_keeps_everything_in_one_run_folder(self):
        out = self.tmp / "run"
        p = self.run_evals("--case", "ask-dont-guess", "--case", "done-needs-qa", "--jobs", "2", "--out", str(out))
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)  # one case failed
        self.assertTrue((out / "plugin/SKILL.md").exists())
        self.assertTrue((out / "plugin/evals/ask-dont-guess/prompt.md").exists())
        self.assertTrue((out / "plugin/tests/fixtures/acme/pmo/config.yaml").exists())
        for c in ("ask-dont-guess", "done-needs-qa"):
            d = out / "cases" / c
            self.assertTrue((d / "eval.log").exists(), c)
            self.assertTrue((d / "aggregate-result.json").exists(), c)
            self.assertEqual((d / "sandbox-1/sealed/proj/cwd/file.md").read_text(encoding="utf-8"), "draft\n", c)
            self.assertTrue((d / "sandbox-1/out/trace.jsonl").exists(), c)
            self.assertEqual((d / "cwd.txt").read_text(encoding="utf-8").strip(), str(out / "plugin"), c)
        self.assertEqual(list((self.tmp / "t").iterdir()), [], "kept sandboxes left in TMPDIR")
        args = (out / "cases/ask-dont-guess/args.txt").read_text(encoding="utf-8").split("\n")
        for flag in ("--keep-temp", "--scaffold", "--trust-plugin"):
            self.assertIn(flag, args)
        self.assertEqual(args[args.index("--model") + 1], "sonnet")
        self.assertEqual(args[args.index("--judge-model") + 1], "sonnet")
        self.assertEqual(args[args.index("--report") + 1], str(out / "cases/ask-dont-guess/report.html"))
        summary = (out / "summary.log").read_text(encoding="utf-8")
        self.assertIn("✓ ask-dont-guess", summary)
        self.assertRegex(summary, r"✗ done-needs-qa .*failed: asks-for-qa")
        self.assertIn("total: 1/2 passed, $0.30", summary)
        self.assertIn("aborted: 0", summary)
        self.assertIn("start  ask-dont-guess", p.stdout)
        self.assertIn("/2]", p.stdout)

    def test_all_pass_exits_zero_and_passes_extra_options(self):
        out = self.tmp / "run"
        p = self.run_evals("--case", "ask-dont-guess", "--runs", "2", "--out", str(out), "--", "--max-cost-usd", "1")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        args = (out / "cases/ask-dont-guess/args.txt").read_text(encoding="utf-8").split("\n")
        self.assertEqual(args[args.index("--runs") + 1], "2")
        self.assertEqual(args[args.index("--max-cost-usd") + 1], "1")

    def test_default_out_is_in_the_repo_logs(self):
        repo = self.tmp / "repo"  # a minimal copy, so the real repo's .logs/ is never written
        (repo / "dev").mkdir(parents=True)
        shutil.copy(ROOT / "dev/run-evals", repo / "dev/run-evals")
        (repo / "evals/ask-dont-guess").mkdir(parents=True)
        (repo / "evals/ask-dont-guess/prompt.md").write_text("x\n", encoding="utf-8")
        (repo / "skills/pmo-docs").mkdir(parents=True)
        (repo / "skills/pmo-docs/SKILL.md").write_text("x\n", encoding="utf-8")
        (repo / "tests/fixtures/acme").mkdir(parents=True)
        p = subprocess.run(["bash", str(repo / "dev/run-evals"), "--case", "ask-dont-guess"], env=self.env,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse((self.tmp / "home").exists())
        runs = list((repo / ".logs/evals").iterdir())
        self.assertEqual(len(runs), 1)
        self.assertRegex(runs[0].name, r"^\d{8}T\d{6}Z$")

    def test_usage_errors(self):
        self.assertEqual(self.run_evals("--case", "no-such-case", "--out", str(self.tmp / "x")).returncode, 2)
        self.assertEqual(self.run_evals("--bogus").returncode, 2)
        self.assertEqual(self.run_evals("--help").returncode, 0)

    def test_aborted_case_with_checkmark_is_not_counted_as_pass(self):
        out = self.tmp / "run"
        p = self.run_evals(
            "--case", "ask-dont-guess", "--case", "credential-refused", "--out", str(out),
            extra_env={"FAKE_ABORT_CASE": "credential-refused"},
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        summary = (out / "summary.log").read_text(encoding="utf-8")
        self.assertIn("✓ ask-dont-guess", summary)
        self.assertNotIn("✓ credential-refused", summary)
        self.assertIn("✗ credential-refused  aborted (cost_ceiling)", summary)
        self.assertIn("total: 1/2 passed", summary)
        self.assertIn("aborted: 1", summary)
        self.assertEqual(list((self.tmp / "t").iterdir()), [], "kept sandboxes left in TMPDIR")
        sandbox_file = out / "cases/credential-refused/sandbox-1/sealed/proj/cwd/file.md"
        self.assertEqual(sandbox_file.read_text(encoding="utf-8"), "draft\n")

    def test_per_run_aborted_in_aggregate_result_fails_run(self):
        out = self.tmp / "run"
        p = self.run_evals(
            "--case", "ask-dont-guess", "--out", str(out),
            extra_env={
                "FAKE_ABORT_CASE": "ask-dont-guess",
                "FAKE_ABORT_JSON": '{"cases": [{"runs": [{"aborted": true, "reason": "rate_limit"}]}]}',
                "FAKE_ABORT_RC": "0",
            },
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        summary = (out / "summary.log").read_text(encoding="utf-8")
        self.assertNotIn("✓ ask-dont-guess", summary)
        self.assertIn("✗ ask-dont-guess  aborted (rate_limit)", summary)
        self.assertIn("total: 0/1 passed", summary)
        self.assertIn("aborted: 1", summary)

    def test_per_run_error_in_arms_is_reported_as_aborted(self):
        out = self.tmp / "run"
        p = self.run_evals(
            "--case", "ask-dont-guess", "--out", str(out),
            extra_env={
                "FAKE_ABORT_CASE": "ask-dont-guess",
                "FAKE_ABORT_JSON": '{"cases": [{"arms": {"with": [{"error": "exit 1: hit 5-hour limit"}]}}]}',
                "FAKE_ABORT_RC": "1",
            },
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        summary = (out / "summary.log").read_text(encoding="utf-8")
        self.assertIn("✗ ask-dont-guess  aborted (exit 1: hit 5-hour limit)", summary)
        self.assertIn("total: 0/1 passed", summary)
        self.assertIn("aborted: 1", summary)

    def test_leftover_sealed_sandbox_after_abort_is_unsealed_and_listed(self):
        out = self.tmp / "run"
        p = self.run_evals(
            "--case", "ask-dont-guess", "--out", str(out),
            extra_env={
                "FAKE_ABORT_CASE": "ask-dont-guess",
                "FAKE_NO_KEPT_CASE": "ask-dont-guess",
            },
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        leftovers = list((self.tmp / "t").iterdir())
        self.assertEqual(len(leftovers), 1)
        d = leftovers[0]
        self.assertTrue(d.name.startswith("claude-eval-"))
        self.assertIn(f"run-evals: leftover sandbox in {self.tmp / 't'}: {d}", p.stdout)
        self.assertEqual((d / "sealed/proj/cwd/file.md").read_text(encoding="utf-8"), "draft\n")
        for sub in (d, d / "sealed", d / "sealed/proj"):
            self.assertEqual(sub.stat().st_mode & 0o700, 0o700, sub)

    def test_failed_sandbox_move_logs_message_and_reports_leftover(self):
        out = self.tmp / "run"
        blocker = out / "cases/ask-dont-guess/sandbox-1"
        blocker.parent.mkdir(parents=True)
        blocker.write_text("blocker", encoding="utf-8")
        p = self.run_evals("--case", "ask-dont-guess", "--out", str(out))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        eval_log = (out / "cases/ask-dont-guess/eval.log").read_text(encoding="utf-8")
        self.assertIn("run-evals: could not move ", eval_log)
        leftovers = list((self.tmp / "t").iterdir())
        self.assertEqual(len(leftovers), 1)
        self.assertIn(f"run-evals: leftover sandbox in {self.tmp / 't'}: {leftovers[0]}", p.stdout)


if __name__ == "__main__":
    unittest.main()
