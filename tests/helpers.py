"""Shared helpers for unit tests running against a temp copy of tests/fixtures/acme."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def tool(name, project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


def set_draft_lang(root: Path, lang: str):
    cfg = root / "pmo/config.yaml"
    text = re.sub(r"(?m)^languages:.*\n(?:[ \t#].*\n|\n)*", "", cfg.read_text(encoding="utf-8"))
    cfg.write_text(text + f"\nlanguages:\n  draft: {lang}\n", encoding="utf-8")


def fill_prose(text: str) -> str:
    return re.sub(r"\{\{[^{}\n]+\}\}", "not recorded", text)


def fill_prose_none(text: str) -> str:
    return re.sub(r"\{\{[^{}\n]+\}\}", "None", text)


def fill_prose_progress(text: str) -> str:
    return re.sub(r"\{\{[^{}\n]+\}\}", "Progress continues on schedule.", text)


def filled(text):
    """The template with every placeholder replaced by a value, as a finished draft would have it."""
    text = text.replace("{{project}}", "Acme").replace("{{manager}}", "Sam").replace("{{date}}", "2026-03-31")
    out = []
    for line in text.splitlines():
        if line.startswith("|") and "{{" in line:
            line = re.sub(r"\{\{[^}]*\}\}", "x", line)
        elif line.strip() == "- {{question}}":
            line = "- None"
        else:
            line = re.sub(r"\{\{[^}]*\}\}", "Done.", line)
        out.append(line)
    return "\n".join(out) + "\n"


class AcmeCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "tests/fixtures/acme", self.root)
        self.addCleanup(shutil.rmtree, self.root.parent, ignore_errors=True)
