#!/usr/bin/env bash
# The test suite, one process per test file, in parallel: same tests as `python3 -m unittest discover tests`, several times faster.
# Run: bash dev/test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 - "$@" <<'PY'
import sys

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 or newer is required.")

import concurrent.futures
import os
import queue
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

USAGE = "Usage: bash dev/test.sh [--help]"
# Slowest modules run first so they overlap with the rest instead of tailing at the end.
SLOW_FIRST = (
    "tests.test_generate",
    "tests.test_publish",
    "tests.test_setup",
    "tests.test_render_views",
    "tests.test_where",
    "tests.test_plugin",
    "tests.test_i18n_generators",
    "tests.test_renumber",
    "tests.test_doc_gen_plan",
    "tests.test_render_views_edges",
    "tests.test_pmo_common",
)


def format_status(
    spinner_char: str,
    done: int,
    total: int,
    width: int,
    elapsed_sec: float,
    failed_count: int,
    running_names: list[str],
    max_cols: int,
) -> str:
    """Build a single-line TTY status string that fits within max_cols."""
    mins, secs = divmod(int(elapsed_sec), 60)
    fail_part = f"{failed_count} failed  " if failed_count else ""
    prefix = f"{spinner_char} [{done:>{width}}/{total}] {mins}:{secs:02d}  {fail_part}"
    if not running_names:
        return prefix[:max_cols]

    label = "running: "
    avail = max_cols - len(prefix) - len(label)
    if avail <= 0:
        return prefix[:max_cols]

    shown: list[str] = []
    used = 0
    for idx, name in enumerate(running_names):
        rem = len(running_names) - idx - 1
        suffix = f" (+{rem})" if rem > 0 else ""
        sep = ", " if shown else ""
        candidate_len = used + len(sep) + len(name)
        if candidate_len + len(suffix) <= avail:
            shown.append(name)
            used = candidate_len
        else:
            if not shown:
                # Fit at least a truncated first name if space allows.
                shown.append(name[: max(1, avail - len(suffix))])
                rem_after = len(running_names) - 1
                suffix = f" (+{rem_after})" if rem_after > 0 else ""
                line = f"{prefix}{label}{shown[0]}{suffix}"
                return line[:max_cols]
            rem_left = len(running_names) - len(shown)
            line = f"{prefix}{label}{', '.join(shown)} (+{rem_left})"
            return line[:max_cols]

    line = f"{prefix}{label}{', '.join(shown)}"
    return line[:max_cols]


def main(argv: list[str]) -> int:
    if any(arg in ("-h", "--help") for arg in argv):
        print(USAGE)
        return 0
    if argv:
        print(f"Unknown argument(s): {' '.join(argv)}\n{USAGE}", file=sys.stderr)
        return 2

    found = [f"tests.{p.stem}" for p in sorted(Path("tests").glob("test_*.py"))]
    if not found:
        print("No test files found under tests/test_*.py.", file=sys.stderr)
        return 1

    present = set(found)
    slow = [m for m in SLOW_FIRST if m in present]
    slow_set = set(slow)
    modules = slow + [m for m in found if m not in slow_set]

    total = len(modules)
    width = len(str(total))
    workers = min(total, os.cpu_count() or 1)
    is_tty = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
    utf8_out = "utf" in (sys.stdout.encoding or "").lower()
    spinner = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏") if utf8_out else ("|", "/", "-", "\\")

    events: queue.Queue = queue.Queue()
    stop = threading.Event()
    procs_lock = threading.Lock()
    active_procs: set[subprocess.Popen] = set()

    def run_module(mod: str) -> None:
        if stop.is_set():
            return
        short_name = mod.removeprefix("tests.test_")
        started = time.monotonic()
        events.put(("start", short_name, started))
        proc: subprocess.Popen | None = None
        try:
            proc = subprocess.Popen(
                [sys.executable, "-m", "unittest", mod],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            with procs_lock:
                if stop.is_set():
                    proc.terminate()
                    return
                active_procs.add(proc)
            out, _ = proc.communicate()
            rc = proc.returncode
        except Exception as exc:  # pragma: no cover - defensive fallback
            out = str(exc)
            rc = 1
        finally:
            if proc is not None:
                with procs_lock:
                    active_procs.discard(proc)
        if not stop.is_set():
            events.put(("done", mod, short_name, rc, time.monotonic() - started, out))

    t0 = time.monotonic()
    running: dict[str, float] = {}
    done = 0
    failed: list[str] = []
    total_tests = 0
    tick = 0

    def draw_tty() -> None:
        cols = max(20, shutil.get_terminal_size((80, 24)).columns - 1)
        names = [k for k, _ in sorted(running.items(), key=lambda kv: kv[1])]
        line = format_status(
            spinner[tick % len(spinner)],
            done,
            total,
            width,
            time.monotonic() - t0,
            len(failed),
            names,
            cols,
        )
        sys.stdout.write(f"\r\033[K{line}")
        sys.stdout.flush()

    def process_event(ev: tuple) -> None:
        nonlocal done, total_tests
        kind = ev[0]
        if kind == "start":
            _, short_name, started_at = ev
            running[short_name] = started_at
            return
        _, mod, short_name, rc, elapsed, out = ev
        running.pop(short_name, None)
        done += 1
        m = re.search(r"^Ran (\d+) tests? in ", out, re.M)
        if m:
            total_tests += int(m.group(1))
        if rc != 0:
            failed.append(mod)
        if is_tty:
            if rc != 0:
                sys.stdout.write(f"\r\033[KFAILED: {mod} ({elapsed:.1f}s)\n{out.rstrip()}\n")
                sys.stdout.flush()
        else:
            if rc == 0:
                print(f"[{done:>{width}}/{total}] ok   {mod} ({elapsed:.1f}s)", flush=True)
            else:
                print(f"[{done:>{width}}/{total}] FAIL {mod} ({elapsed:.1f}s)\n{out.rstrip()}\n", flush=True)

    if is_tty:
        draw_tty()
    else:
        print(f"Running {total} test files ({workers} workers)...", flush=True)

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
    try:
        futures = [executor.submit(run_module, mod) for mod in modules]
        while done < total:
            try:
                ev = events.get(timeout=0.2)
                process_event(ev)
                while True:
                    try:
                        process_event(events.get_nowait())
                    except queue.Empty:
                        break
            except queue.Empty:
                pass
            if is_tty and done < total:
                tick += 1
                draw_tty()
            if all(f.done() for f in futures) and events.empty() and done < total:
                break
    except KeyboardInterrupt:
        stop.set()
        with procs_lock:
            procs = list(active_procs)
        for proc in procs:
            try:
                proc.terminate()
            except OSError:
                pass
        for proc in procs:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except OSError:
                    pass
        executor.shutdown(wait=False, cancel_futures=True)
        if is_tty:
            sys.stdout.write("\r\033[K")
            sys.stdout.flush()
        print("Interrupted.", flush=True)
        return 130
    finally:
        executor.shutdown(wait=True, cancel_futures=True)

    if is_tty:
        sys.stdout.write("\r\033[K")
        sys.stdout.flush()

    total_elapsed = time.monotonic() - t0
    if failed:
        print(
            f"FAILED: {len(failed)} of {total} test files failed ({', '.join(failed)}) in {total_elapsed:.1f}s",
            flush=True,
        )
        return 1

    tests_note = f" ({total_tests} tests)" if total_tests else ""
    print(f"all {total} test files passed{tests_note} in {total_elapsed:.1f}s", flush=True)
    return 0


sys.exit(main(sys.argv[1:]))
PY
