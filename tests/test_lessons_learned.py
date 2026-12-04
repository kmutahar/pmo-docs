"""Tests for the lessons-learned document type and generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_lessons_learned"""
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
TEMPLATE = REPO / "skills/pmo-docs/assets/templates/lessons-learned.md"
HEADINGS = [
    "What went well",
    "What to change next time",
    "Lessons by category",
    "Patterns that repeated",
    "Follow-ups still open",
    "Open questions",
]
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def run(script, root, *args):
    p = subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--project", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def fill_agent_sections(text):
    """Replace the agent-authored synthesis placeholders left by generate.py."""
    return text.replace("- {{item}}", "- Verified practice.").replace("- {{pattern}}", "- None")


class LessonsLearned(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "acme"
        shutil.copytree(REPO / "examples/acme", self.root)
        self.addCleanup(shutil.rmtree, self.root.parent, ignore_errors=True)

    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, HEADINGS)

    def test_where_finds_the_type_and_document_path(self):
        code, out, err = run("where.py", self.root, "lessons-learned")
        self.assertEqual(code, 0, err)
        self.assertIn("document: pmo/documents/Lessons learned.md", out)
        self.assertIn("template_exists: yes", out)
        self.assertIn("generated_from: lessons, issues, changes", out)

    def test_generate_on_acme_groups_by_category_and_lists_open_followups(self):
        code, out, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote pmo/documents/Lessons learned.md", out)
        self.assertEqual(err.strip(), "")

        doc = self.root / "pmo/documents/Lessons learned.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("type: lessons-learned", text)
        self.assertIn("status: draft", text)
        self.assertIn("source_hashes: {lessons:", text)
        self.assertRegex(text, r'source_hashes: \{lessons: "[0-9a-f]+", issues: "[0-9a-f]+", changes: "[0-9a-f]+"\}')
        self.assertIn("**Lessons:** 3 total - **Open:** 2 - **Closed:** 1 - **Categories:** 3", text)

        # Categories follow vocab.lesson_category order: process, technical, communication
        self.assertLess(text.index("### process"), text.index("### technical"))
        self.assertLess(text.index("### technical"), text.index("### communication"))

        # Uses roster names, not slugs, and includes recommendation and status
        self.assertIn("| `LL-001` | build | Scope changes were agreed in chat and never logged | No rule for where a change request is recorded | Log every scope change as a change entry the same day | Sam Example | applied |", text)
        self.assertIn("| `LL-002` | test | Staging data drifted from production | The seed script was replaced without updating the test data facts | Review the facts register when a seed or fixture script changes | Alice Example | open |", text)
        self.assertIn("| `LL-003` | design | Web and platform teams named the same screen differently | No shared glossary for screen names | Add screen names to the project glossary before design review | Bob Example | open |", text)

        # Follow-ups still open includes only non-closed lessons (LL-002, LL-003, not LL-001)
        followups = text.split("## Follow-ups still open", 1)[1].split("## Open questions", 1)[0]
        self.assertNotIn("`LL-001`", followups)
        self.assertIn("| `LL-002` | technical | Review the facts register when a seed or fixture script changes | Alice Example |", followups)
        self.assertIn("| `LL-003` | communication | Add screen names to the project glossary before design review | Bob Example |", followups)

        # Only prose synthesis placeholders remain; filling them passes structure_check
        placeholders = set(re.findall(r"\{\{([^}]*)\}\}", re.sub(r"<!--.*?-->", "", text, flags=re.S)))
        self.assertEqual(placeholders, {"item", "pattern"})
        doc.write_text(fill_agent_sections(text), encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_groups_three_lessons_in_two_categories(self):
        (self.root / "pmo/registers/lessons.yaml").write_text(
            "lessons:\n"
            "  - {id: LL-001, phase: test, category: technical, summary: Flaky seed data, root_cause: Unpinned seed order, recommendation: Pin seed ordering, owner: alice, status: applied, origin: stated}\n"
            "  - {id: LL-002, phase: build, category: process, summary: Missed change log, root_cause: Informal chat agreement, recommendation: Log changes the same day, owner: sam, status: open, origin: stated}\n"
            "  - {id: LL-003, phase: deploy, category: technical, summary: Slow rollbacks, root_cause: Manual steps, recommendation: Automate rollback script, owner: bob, status: dropped, origin: stated}\n",
            encoding="utf-8",
        )
        code, out, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("**Lessons:** 3 total - **Open:** 1 - **Closed:** 2 - **Categories:** 2", out)
        # process precedes technical per vocab.lesson_category even though LL-001 is technical
        self.assertLess(out.index("### process"), out.index("### technical"))
        proc_sec = out.split("### process", 1)[1].split("### technical", 1)[0]
        tech_sec = out.split("### technical", 1)[1].split("## Patterns that repeated", 1)[0]
        self.assertIn("`LL-002`", proc_sec)
        self.assertNotIn("`LL-001`", proc_sec)
        self.assertIn("`LL-001`", tech_sec)
        self.assertIn("`LL-003`", tech_sec)
        self.assertLess(tech_sec.index("`LL-001`"), tech_sec.index("`LL-003`"))
        followups = out.split("## Follow-ups still open", 1)[1].split("## Open questions", 1)[0]
        self.assertIn("`LL-002`", followups)
        self.assertNotIn("`LL-001`", followups)
        self.assertNotIn("`LL-003`", followups)

    def test_empty_lessons_register_emits_clear_message_and_valid_draft(self):
        (self.root / "pmo/registers/lessons.yaml").write_text("lessons: []\n", encoding="utf-8")
        code, out, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        self.assertIn("note: lessons register has no entries", err)

        doc = self.root / "pmo/documents/Lessons learned.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("**Lessons:** 0 total - **Open:** 0 - **Closed:** 0 - **Categories:** 0", text)
        self.assertIn("No lessons recorded in `pmo/registers/lessons.yaml` yet.", text)
        followups = text.split("## Follow-ups still open", 1)[1].split("## Open questions", 1)[0]
        self.assertIn("| None |  |  |  |", followups)

        doc.write_text(fill_agent_sections(text), encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_missing_lessons_register_emits_clear_message_and_valid_draft(self):
        (self.root / "pmo/registers/lessons.yaml").unlink()
        code, out, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: lessons register has no entries", err)
        self.assertIn('lessons: "none"', out)
        self.assertIn("No lessons recorded in `pmo/registers/lessons.yaml` yet.", out)

    def test_rerun_refuses_to_overwrite_existing_document(self):
        code, _, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Lessons learned.md"
        doc.write_text(doc.read_text(encoding="utf-8") + "\nHand edit.\n", encoding="utf-8")
        code2, _, err2 = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31")
        self.assertEqual(code2, 3)
        self.assertIn("already exists", err2)
        self.assertIn("Hand edit.", doc.read_text(encoding="utf-8"))

    def test_empty_followup_cell_fails_declared_check(self):
        code, _, err = run("generate.py", self.root, "lessons-learned", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/Lessons learned.md"
        text = fill_agent_sections(doc.read_text(encoding="utf-8"))
        before, after = text.split("## Follow-ups still open", 1)
        after = after.replace("| Alice Example |", "|  |", 1)
        doc.write_text(before + "## Follow-ups still open" + after, encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 1, chk_out + chk_err)
        self.assertIn("Owner", chk_out + chk_err)

    def test_docs_and_playbooks_name_lessons_learned(self):
        self.assertIn("## Lessons learned", (REPO / "skills/pmo-docs/references/govern.md").read_text(encoding="utf-8"))
        self.assertIn("lessons learned document", (REPO / "skills/pmo-docs/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("`lessons-learned`", (REPO / "GLOSSARY.md").read_text(encoding="utf-8"))
        self.assertIn("`lessons-learned`", (REPO / "skills/pmo-docs/references/extend.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
