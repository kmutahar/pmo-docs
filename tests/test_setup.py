"""Tests for scripts/setup.py on an empty temp folder. Run from the repo root: python3 -m unittest tests.test_setup"""
import shutil
import subprocess
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/pmo-docs/scripts"
sys.dont_write_bytecode = True  # importing the shipped scripts must leave no __pycache__
sys.path.insert(0, str(SCRIPTS))
import pmo_common as pc  # noqa: E402
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # child scripts must leave no __pycache__ either


def tool(name, project, *args):
    p = subprocess.run([sys.executable, str(SCRIPTS / name), "--project", str(project), *args], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout, p.stderr


class Setup(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "proj"
        self.root.mkdir()

    def tearDown(self):
        shutil.rmtree(self.root.parent)

    def test_setup_check_reports_old_quoting_until_requoted(self):
        shutil.copytree(REPO / "tests/fixtures/acme", self.root / "acme")
        acme = self.root / "acme"
        out = tool("setup.py", acme)[1]
        self.assertIn("use old quoting: run register.py requote", out)
        self.assertEqual(tool("register.py", acme, "requote", "--apply")[0], 0)
        self.assertNotIn("old quoting", tool("setup.py", acme)[1])

    def test_creates_a_project_that_validates(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo", "--manager", "Pat Example")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / "pmo/config.yaml").exists())
        self.assertTrue((self.root / "pmo/house-rules.md").exists())
        self.assertTrue((self.root / "pmo/documents").is_dir())
        self.assertTrue((self.root / "pmo/bin/pmo").is_file())
        self.assertEqual((self.root / "pmo/bin/pmo").stat().st_mode & 0o777, 0o755)
        self.assertTrue((self.root / "pmo/.gitignore").is_file())
        self.assertEqual((self.root / "pmo/.gitignore").read_text(encoding="utf-8"), ".me\n")
        self.assertIn("created: pmo/.gitignore", out)
        cfg = pc.load_config(self.root)
        self.assertEqual(cfg["project"]["name"], "Demo")
        self.assertEqual(cfg["project"]["manager"], "Pat Example")
        optional = {"requirements", "tests", "environments", "permissions", "facts", "lessons", "benefits", "stakeholders", "vendors", "raci", "questions"}
        self.assertEqual(len(cfg["registers"]), 27)
        for name, reg in cfg["registers"].items():
            dest = self.root / cfg["paths"]["registers"] / reg["file"]
            self.assertEqual(dest.exists(), name not in optional, name)
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 0)
        self.assertEqual(tool("docs_audit.py", self.root)[0], 0)
        self.assertEqual(tool("structure_check.py", self.root)[0], 0)

    def test_config_is_sparse(self):
        tool("setup.py", self.root, "--name", "Demo")
        import yaml
        mine = yaml.safe_load((self.root / "pmo/config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(set(mine), {"schema_version", "skill_version", "project"})
        self.assertEqual(mine["project"], {"name": "Demo", "manager": None})  # unknown values stay null

    def test_priority_order_flag(self):
        tool("setup.py", self.root, "--priority-order", "urgent,normal")
        cfg = pc.load_config(self.root)
        self.assertEqual(cfg["vocab"]["priority_order"], ["urgent", "normal"])

    def test_week_start_flag(self):
        # --week-start saturday writes it
        tool("setup.py", self.root, "--name", "Demo", "--week-start", "saturday")
        cfg = pc.load_config(self.root)
        self.assertEqual(cfg["project"]["week_start"], "saturday")
        import yaml
        mine = yaml.safe_load((self.root / "pmo/config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(mine["project"]["week_start"], "saturday")

    def test_week_start_monday_omitted_from_sparse_config(self):
        # --week-start monday writes nothing for it
        tool("setup.py", self.root, "--name", "Demo", "--week-start", "monday")
        import yaml
        mine = yaml.safe_load((self.root / "pmo/config.yaml").read_text(encoding="utf-8"))
        self.assertNotIn("week_start", mine["project"])

    def test_week_start_bad_day_exits_2_and_writes_nothing(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo", "--week-start", "someday")
        self.assertEqual(code, 2)
        self.assertFalse((self.root / "pmo").exists())

    def test_stage_flag(self):
        tool("setup.py", self.root, "--stage", "pre-project")
        self.assertEqual(pc.load_config(self.root)["project"]["stage"], "pre-project")
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 0)

    def test_default_stage_omitted_from_sparse_config(self):
        tool("setup.py", self.root, "--stage", "active")
        self.assertNotIn("stage:", (self.root / "pmo/config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(pc.load_config(self.root)["project"]["stage"], "active")

    def test_bad_stage_exits_2_and_writes_nothing(self):
        code, _, err = tool("setup.py", self.root, "--stage", "someday")
        self.assertEqual(code, 2)
        self.assertIn("pre-project", err)
        self.assertFalse((self.root / "pmo").exists())

    def test_never_overwrites(self):
        tool("setup.py", self.root, "--name", "First")
        reg = self.root / "pmo/registers/tasks.yaml"
        reg.write_text("tasks:\n  - {id: T-001, title: Mine, status: done}\n", encoding="utf-8")
        before = (self.root / "pmo/config.yaml").read_text(encoding="utf-8")
        code, out, _ = tool("setup.py", self.root, "--name", "Second")
        self.assertEqual(code, 0)
        self.assertIn("already", out.lower())
        self.assertEqual((self.root / "pmo/config.yaml").read_text(encoding="utf-8"), before)
        self.assertIn("Mine", reg.read_text(encoding="utf-8"))

    def test_existing_register_is_kept_when_config_is_missing(self):
        (self.root / "pmo/registers").mkdir(parents=True)
        reg = self.root / "pmo/registers/tasks.yaml"
        reg.write_text("tasks:\n  - {id: T-001, title: Mine, status: done}\n", encoding="utf-8")
        self.assertEqual(tool("setup.py", self.root)[0], 0)
        self.assertIn("Mine", reg.read_text(encoding="utf-8"))

    def test_newer_schema_version_in_check_mode_exits_2(self):
        (self.root / "pmo").mkdir()
        (self.root / "pmo/config.yaml").write_text("schema_version: 99\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root)
        self.assertEqual(code, 2, out + err)

    def test_failing_view_render_exits_1_with_errors(self):
        (self.root / "pmo/registers").mkdir(parents=True)
        (self.root / "pmo/registers/tasks.yaml").write_text("tasks:\n  - {id: T-001, title: x, bogus_field: 1}\n", encoding="utf-8")
        code, out, _ = tool("setup.py", self.root)
        self.assertEqual(code, 1)
        self.assertIn("ERROR", out)

    def test_string_exit_from_render_views_is_reported(self):
        import io, contextlib, setup, render_views
        out = io.StringIO()
        with mock.patch.object(render_views, "main", side_effect=SystemExit("boom")), contextlib.redirect_stdout(out):
            code = setup.main(["--project", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("boom", out.getvalue())

    def test_prints_hook_line(self):
        out = tool("setup.py", self.root)[1]
        self.assertIn("pmo/bin/pmo render_views --check", out)

    def test_permissions_write_creates_the_claude_folder(self):
        code, out, err = tool("setup.py", self.root, "--permissions", "--yes")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / ".claude/settings.local.json").is_file())
        self.assertIn(".claude/settings.local.json", (self.root / ".gitignore").read_text().splitlines())
        tool("setup.py", self.root, "--permissions", "--yes")
        self.assertEqual((self.root / ".gitignore").read_text().count("settings.local.json"), 1)

    def test_permissions_gitignore_keeps_old_lines_and_adds_a_commented_block(self):
        gi = self.root / ".gitignore"
        gi.write_text("node_modules/\n.env")
        tool("setup.py", self.root, "--permissions", "--yes")
        lines = gi.read_text().split("\n")
        self.assertEqual(lines[:3], ["node_modules/", ".env", ""])
        self.assertTrue(lines[3].startswith("# "))
        self.assertEqual(lines[4:], [".claude/settings.local.json", ""])

    def test_permissions_show_then_write_keeps_other_settings(self):
        import json
        s = self.root / ".claude/settings.local.json"
        s.parent.mkdir()
        s.write_text(json.dumps({"enabledPlugins": {"x": True}, "permissions": {"allow": ["Bash(ls)"]}}))
        code, out, err = tool("setup.py", self.root, "--permissions")
        self.assertEqual(code, 0, err)
        self.assertIn("ask the user", out)
        self.assertEqual(json.loads(s.read_text())["permissions"]["allow"], ["Bash(ls)"])
        code, out, err = tool("setup.py", self.root, "--permissions", "--yes")
        data = json.loads(s.read_text())
        self.assertEqual(data["enabledPlugins"], {"x": True})
        self.assertEqual(data["permissions"]["allow"][0], "Bash(ls)")
        self.assertTrue(any("where.py *" in r for r in data["permissions"]["allow"]))
        self.assertTrue(any("register.py *" in r for r in data["permissions"]["allow"]))
        self.assertTrue(any(r.startswith("Read(//") for r in data["permissions"]["allow"]))
        n = len(data["permissions"]["allow"])
        tool("setup.py", self.root, "--permissions", "--yes")
        self.assertEqual(len(json.loads(s.read_text())["permissions"]["allow"]), n)

    def test_permissions_refuse_a_broken_settings_file(self):
        s = self.root / ".claude/settings.local.json"
        s.parent.mkdir()
        s.write_text("{nope")
        code, out, err = tool("setup.py", self.root, "--permissions", "--yes")
        self.assertEqual(code, 2)
        self.assertEqual(s.read_text(), "{nope")

    def test_launcher_flag_on_existing_project(self):
        tool("setup.py", self.root, "--name", "Demo")
        (self.root / "pmo/bin/pmo").unlink()
        code, out, err = tool("setup.py", self.root, "--launcher")
        self.assertEqual(code, 0, err)
        self.assertIn("created: pmo/bin/pmo", out)
        self.assertTrue((self.root / "pmo/bin/pmo").is_file())
        self.assertEqual((self.root / "pmo/bin/pmo").stat().st_mode & 0o777, 0o755)
        code, out, err = tool("setup.py", self.root, "--launcher")
        self.assertEqual(code, 0, err)
        self.assertIn("kept: pmo/bin/pmo", out)

    def test_launcher_flag_replaces_a_differing_launcher(self):
        tool("setup.py", self.root, "--name", "Demo")
        dest = self.root / "pmo/bin/pmo"
        dest.write_text("custom content\n", encoding="utf-8")
        dest.chmod(0o644)
        code, out, err = tool("setup.py", self.root, "--launcher")
        self.assertEqual(code, 0, out + err)
        self.assertIn("updated: pmo/bin/pmo", out)
        starter = REPO / "skills/pmo-docs/assets/starter/bin/pmo"
        self.assertEqual(dest.read_bytes(), starter.read_bytes())
        self.assertEqual(dest.stat().st_mode & 0o777, 0o755)

    def test_fresh_setup_existing_differs_exits_1_and_writes_nothing(self):
        (self.root / "pmo/bin").mkdir(parents=True)
        (self.root / "pmo/bin/pmo").write_text("custom content\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 1)
        self.assertIn("differs", out + err)
        self.assertFalse((self.root / "pmo/config.yaml").exists())

    def test_fresh_setup_existing_matches_kept(self):
        starter = REPO / "skills/pmo-docs/assets/starter/bin/pmo"
        (self.root / "pmo/bin").mkdir(parents=True)
        shutil.copyfile(starter, self.root / "pmo/bin/pmo")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("kept: pmo/bin/pmo", out)

    def test_bad_flag_values_exit_2(self):
        self.assertEqual(tool("setup.py", self.root, "--bogus-flag")[0], 2)
        self.assertFalse((self.root / "pmo").exists())

    def test_missing_project_folder_exits_2(self):
        self.assertEqual(tool("setup.py", self.root / "nope")[0], 2)

    def test_unreadable_config_is_reported(self):
        (self.root / "pmo").mkdir()
        text = "project: [unclosed\n"
        (self.root / "pmo/config.yaml").write_text(text, encoding="utf-8")
        code, out, err = tool("setup.py", self.root)
        self.assertEqual(code, 2, out + err)
        self.assertIn("is not readable", out + err)
        self.assertNotIn("schema_version is current", out + err)
        self.assertEqual((self.root / "pmo/config.yaml").read_text(encoding="utf-8"), text)

    def test_launcher_symlink_out_is_refused(self):
        outside = self.root.parent / "outside-launcher"
        (self.root / "pmo/bin").mkdir(parents=True)
        (self.root / "pmo/bin/pmo").symlink_to(outside)
        code, out, err = tool("setup.py", self.root, "--launcher")
        self.assertEqual(code, 2, out + err)
        self.assertIn("must stay inside the project", out + err)
        self.assertFalse(outside.exists())

    def test_gitignore_symlink_out_is_refused(self):
        outside = self.root.parent / "outside-gitignore"
        (self.root / "pmo").mkdir(parents=True)
        (self.root / "pmo/.gitignore").symlink_to(outside)
        code, out, err = tool("setup.py", self.root, "--name", "X", "--manager", "Y")
        self.assertEqual(code, 2, out + err)
        self.assertIn("must stay inside the project", out + err)
        self.assertFalse(outside.exists())
        self.assertFalse((self.root / "pmo/config.yaml").exists())

    def test_existing_config_schema_version_messages(self):
        (self.root / "pmo").mkdir()
        cfg = self.root / "pmo/config.yaml"
        for text, expect, want in (
            ("schema_version: 0\n", "a migration is due", 0),
            ("schema_version: abc\n", "a migration is due", 0),  # not an int counts as 1
            ("- a list\n", "a migration is due", 0),  # not a mapping counts as 1
            ("", "a migration is due", 0),  # no key counts as 1
            (f"schema_version: {pc.SCHEMA_VERSION}\n", "schema_version is current", 0),
            (f"schema_version: {pc.SCHEMA_VERSION + 1}\n", "out of date", 2),
        ):
            with self.subTest(text=text):
                cfg.write_text(text, encoding="utf-8")
                code, out, err = tool("setup.py", self.root)
                self.assertEqual(code, want, out + err)
                self.assertIn(expect, out)
                self.assertEqual(cfg.read_text(encoding="utf-8"), text)

    def test_name_and_manager_with_quotes_unicode_and_hash_round_trip(self):
        name, manager = 'مشروع: "x" # y', "O'Brien"
        self.assertEqual(tool("setup.py", self.root, "--name", name, "--manager", manager)[0], 0)
        cfg = pc.load_config(self.root)
        self.assertEqual((cfg["project"]["name"], cfg["project"]["manager"]), (name, manager))

    def test_bad_priority_order_exits_2_and_writes_nothing(self):
        for bad in ("", "a,,b", "a, ,b", ","):
            with self.subTest(value=bad):
                code, _, err = tool("setup.py", self.root, "--priority-order", bad)
                self.assertEqual(code, 2)
                self.assertIn("--priority-order", err)
                self.assertFalse((self.root / "pmo").exists())

    def test_priority_order_is_trimmed(self):
        tool("setup.py", self.root, "--priority-order", " urgent , normal ")
        self.assertEqual(pc.load_config(self.root)["vocab"]["priority_order"], ["urgent", "normal"])

    def test_week_start_is_case_sensitive(self):
        self.assertEqual(tool("setup.py", self.root, "--week-start", "Monday")[0], 2)
        self.assertFalse((self.root / "pmo").exists())

    def test_existing_house_rules_and_gitkeep_are_kept(self):
        (self.root / "pmo/documents").mkdir(parents=True)
        (self.root / "pmo/house-rules.md").write_text("# Mine\n", encoding="utf-8")
        (self.root / "pmo/documents/.gitkeep").write_text("", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("kept: pmo/house-rules.md", out)
        self.assertIn("kept: pmo/documents/.gitkeep", out)
        self.assertEqual((self.root / "pmo/house-rules.md").read_text(encoding="utf-8"), "# Mine\n")

    def test_launcher_flag_without_a_config_creates_only_the_launcher(self):
        code, out, err = tool("setup.py", self.root, "--launcher")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.root / "pmo/bin/pmo").is_file())
        self.assertFalse((self.root / "pmo/config.yaml").exists())

    def test_setup_is_repeatable_and_leaves_the_files_byte_identical(self):
        tool("setup.py", self.root, "--name", "Demo")
        snap = {p: p.read_bytes() for p in (self.root / "pmo").rglob("*") if p.is_file()}
        self.assertEqual(tool("setup.py", self.root, "--name", "Other")[0], 0)
        self.assertEqual(snap, {p: p.read_bytes() for p in (self.root / "pmo").rglob("*") if p.is_file()})

    def test_setup_creates_gitignore_with_me(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("created: pmo/.gitignore", out)
        gi = self.root / "pmo/.gitignore"
        self.assertTrue(gi.is_file())
        self.assertEqual(gi.read_text(encoding="utf-8"), ".me\n")

    def test_setup_keeps_existing_gitignore_with_me(self):
        (self.root / "pmo").mkdir(parents=True)
        gi = self.root / "pmo/.gitignore"
        gi.write_text("# local\n.me\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("kept: pmo/.gitignore", out)
        self.assertEqual(gi.read_text(encoding="utf-8"), "# local\n.me\n")

    def test_setup_appends_me_to_existing_gitignore_without_me(self):
        (self.root / "pmo").mkdir(parents=True)
        gi = self.root / "pmo/.gitignore"
        gi.write_text("local/\n*.tmp\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("updated: pmo/.gitignore", out)
        self.assertEqual(gi.read_text(encoding="utf-8"), "local/\n*.tmp\n.me\n")

    def test_setup_creates_the_inbox_and_ignores_its_contents(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("created: pmo/inbox/.gitignore", out)
        self.assertEqual((self.root / "pmo/inbox/.gitignore").read_text(), "*\n!.gitignore\n!.ignore\n")
        self.assertEqual((self.root / "pmo/inbox/.ignore").read_text(), "!*\n")

    def test_setup_run_again_keeps_gitignore(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertIn("created: pmo/.gitignore", out)
        gi = self.root / "pmo/.gitignore"
        self.assertEqual(gi.read_text(encoding="utf-8"), ".me\n")
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        self.assertEqual(gi.read_text(encoding="utf-8"), ".me\n")

    def test_unicode_name_is_written_as_is(self):
        name = "".join(chr(c) for c in (0x645, 0x634, 0x631, 0x648, 0x639))
        code, out, err = tool("setup.py", self.root, "--name", name)
        self.assertEqual(code, 0, out + err)
        text = (self.root / "pmo/config.yaml").read_text(encoding="utf-8")
        self.assertIn(name, text)
        self.assertNotIn(chr(92) + "u0645", text)

    def test_failed_render_still_lists_what_was_written(self):
        (self.root / "pmo/registers").mkdir(parents=True)
        (self.root / "pmo/registers/tasks.yaml").write_text(
            "tasks:\n  - {id: Q-9, title: A, status: nonsense}\n", encoding="utf-8"
        )
        code, out, _ = tool("setup.py", self.root)
        self.assertEqual(code, 1)
        self.assertIn("created: pmo/config.yaml", out)
        self.assertIn("views not written", out)
        code2, out2, err2 = tool("setup.py", self.root)
        self.assertEqual(code2, 0, out2 + err2)
        self.assertIn("already set up", out2)

    def test_house_rules_point_to_skill_md(self):
        code, out, err = tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(code, 0, err)
        text = (self.root / "pmo/house-rules.md").read_text(encoding="utf-8")
        self.assertNotIn("take precedence", text)
        self.assertIn("definition of done", text)
        self.assertIn("House rules and lookup", text)

    def test_mid_setup_failure_leaves_no_config_and_recovers(self):
        import setup
        with mock.patch.object(setup.shutil, "copyfile", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                setup.main(["--project", str(self.root), "--name", "Demo", "--manager", "Pat Example"])
        self.assertFalse((self.root / "pmo/config.yaml").exists())
        code, out, err = tool("setup.py", self.root, "--name", "Demo", "--manager", "Pat Example")
        self.assertEqual(code, 0, out + err)
        self.assertTrue((self.root / "pmo/config.yaml").exists())
        self.assertTrue((self.root / "pmo/bin/pmo").is_file())
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 0)

    def test_help(self):
        self.assertEqual(tool("setup.py", self.root, "--help")[0], 0)


def tree(root):
    """{relative path: bytes} of every file under root."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in Path(root).rglob("*") if p.is_file()}


class Update(unittest.TestCase):
    """setup.py --update and the automatic step of render_views.py. Acme may be a release behind later, so no test assumes it is current."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp()) / "proj"
        self.root.mkdir()
        self.addCleanup(shutil.rmtree, self.root.parent)
        self.version = pc.skill_version()
        self.cfg = self.root / "pmo/config.yaml"

    def old_project(self):
        """A project set up by an older skill: no inbox, no skill_version, a differing launcher, a stale catalogue view."""
        tool("setup.py", self.root, "--name", "Demo")
        shutil.rmtree(self.root / "pmo/inbox")
        (self.root / "pmo/.gitignore").unlink()
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8").replace(f'skill_version: "{self.version}"\n', ""), encoding="utf-8")
        (self.root / "pmo/bin/pmo").write_text("#!/bin/sh\n# old launcher\n", encoding="utf-8")
        (self.root / "pmo/views/catalogue.md").write_text("<!-- GENERATED by render_views.py from x. -->\nstale\n", encoding="utf-8")

    def schema_1(self):
        shutil.copytree(REPO / "tests/fixtures/acme-0.1", self.root, dirs_exist_ok=True)

    def test_fresh_setup_writes_skill_version_quoted_after_schema_version(self):
        tool("setup.py", self.root, "--name", "Demo")
        self.assertEqual(self.cfg.read_text(encoding="utf-8").splitlines()[:2], [f"schema_version: {pc.SCHEMA_VERSION}", f'skill_version: "{self.version}"'])

    def test_update_stops_first_at_a_hand_written_view(self):
        self.schema_1()
        (self.root / "pmo/views").mkdir(exist_ok=True)
        (self.root / "pmo/views/goals.md").write_text("mine\n", encoding="utf-8")
        (self.root / "pmo/views/vendors.md").write_text("no vendors register, so this is in nobody's way\n", encoding="utf-8")
        before = tree(self.root)
        for extra in (["--dry-run"], []):
            code, out, err = tool("setup.py", self.root, "--update", *extra)
            self.assertEqual(code, 1, out + err)
            self.assertIn("pmo/views/goals.md was not written by this script", err)
            self.assertNotIn("vendors.md", err)
            self.assertEqual(tree(self.root), before)
        (self.root / "pmo/views/goals.md").unlink()
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 0, out + err)

    def test_dry_run_writes_nothing_and_lists_the_changes(self):
        self.old_project()
        before = tree(self.root)
        code, out, err = tool("setup.py", self.root, "--update", "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(tree(self.root), before)
        for want in ("add: pmo/inbox/.gitignore", "add: pmo/.gitignore", "update: pmo/bin/pmo", "rewrite: the views", f"set: skill_version none -> {self.version}"):
            self.assertIn(want, out)

    def test_update_brings_an_old_project_current(self):
        self.old_project()
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(pc.version_cmp(self.root), 0)
        self.assertEqual((self.root / "pmo/inbox/.gitignore").read_text(), "*\n!.gitignore\n!.ignore\n")
        self.assertEqual((self.root / "pmo/.gitignore").read_text(), ".me\n")
        self.assertEqual((self.root / "pmo/bin/pmo").read_bytes(), pc.LAUNCHER.read_bytes())
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 0)
        self.assertIn("nothing: pmo/ is current", tool("setup.py", self.root, "--update", "--dry-run")[1])

    def test_update_keeps_an_edited_inbox_file(self):
        self.old_project()
        (self.root / "pmo/inbox").mkdir()
        (self.root / "pmo/inbox/.gitignore").write_text("mine\n", encoding="utf-8")
        self.assertEqual(tool("setup.py", self.root, "--update")[0], 0)
        self.assertEqual((self.root / "pmo/inbox/.gitignore").read_text(), "mine\n")
        self.assertTrue((self.root / "pmo/inbox/.ignore").is_file())

    def test_schema_1_project_renders_nothing_until_updated(self):
        self.schema_1()
        before = tree(self.root)
        code, out, _ = tool("render_views.py", self.root)
        self.assertEqual(code, 0)
        self.assertIn("--update --dry-run", out)
        self.assertEqual(tree(self.root), before)
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 0, out + err)
        self.assertLess(out.index("0002_goals_register"), out.index("0003_status_report_heading"))
        self.assertLess(out.index("0003_status_report_heading"), out.index("0001_pad_ids"))
        self.assertEqual(pc.load_config(self.root)["schema_version"], 2)
        self.assertEqual(pc.version_cmp(self.root), 0)
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 0)

    def test_a_failing_migration_stops_and_sets_nothing(self):
        self.schema_1()
        (self.root / "pmo/registers/goals.yaml").write_text("goals: []\n", encoding="utf-8")  # 0002 refuses: both priorities.yaml and goals.yaml exist
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 2, out + err)
        self.assertIn("0002_goals_register.py failed", err)
        text = self.cfg.read_text(encoding="utf-8")
        self.assertIn("schema_version: 1", text)
        self.assertNotIn("skill_version", text)

    def test_plain_setup_on_a_behind_project_names_the_update(self):
        self.old_project()
        before = tree(self.root)
        out = tool("setup.py", self.root)[1]
        self.assertIn("pmo/bin/pmo setup --update --dry-run", out)
        self.assertEqual(tree(self.root), before)

    def test_check_writes_nothing_on_a_behind_project(self):
        self.old_project()
        before = tree(self.root)
        self.assertEqual(tool("render_views.py", self.root, "--check")[0], 1)  # the stale catalogue
        self.assertEqual(tree(self.root), before)

    def test_render_adds_safe_files_and_lists_what_is_pending(self):
        self.old_project()
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertTrue((self.root / "pmo/inbox/.ignore").is_file())
        self.assertTrue((self.root / "pmo/.gitignore").is_file())
        self.assertIn("still pending: pmo/bin/pmo", out)
        self.assertNotIn("skill_version", self.cfg.read_text(encoding="utf-8"))  # the launcher still differs
        self.assertEqual((self.root / "pmo/bin/pmo").read_text(), "#!/bin/sh\n# old launcher\n")

    def test_render_sets_skill_version_when_nothing_is_pending(self):
        self.old_project()
        tool("setup.py", self.root, "--launcher")
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("pending", out)
        self.assertEqual(pc.version_cmp(self.root), 0)

    def test_a_current_project_gets_no_extra_output_or_writes(self):
        tool("setup.py", self.root, "--name", "Demo")
        tool("render_views.py", self.root)
        before = tree(self.root)
        code, out, _ = tool("render_views.py", self.root)
        self.assertEqual(out.count("\n"), 1, out)  # only the usual "registers valid" line
        self.assertEqual(tree(self.root), before)

    def test_a_project_newer_than_the_skill_changes_nothing(self):
        tool("setup.py", self.root, "--name", "Demo")
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8").replace(f'"{self.version}"', '"99.0.0"'), encoding="utf-8")
        shutil.rmtree(self.root / "pmo/inbox")
        before = tree(self.root)
        for args in (("render_views.py",), ("setup.py", "--update"), ("setup.py", "--update", "--dry-run")):
            code, out, err = tool(*args[:1], self.root, *args[1:])
            self.assertEqual(code, 2, out + err)
            self.assertIn("update the skill", out + err)
        self.assertEqual(tree(self.root), before)

    def test_update_needs_a_project_and_dry_run_needs_update(self):
        self.assertEqual(tool("setup.py", self.root, "--update")[0], 2)
        self.assertEqual(tool("setup.py", self.root, "--dry-run")[0], 2)
        self.assertFalse((self.root / "pmo").exists())

    def test_skill_version_text_or_null_passes_config_errors(self):
        import render_views
        cfg = pc.load_config(REPO / "tests/fixtures/acme")
        for value, ok in (("1.3.0", True), (None, True), (3, False), (["1"], False)):
            with self.subTest(value=value):
                bad = [e for e in render_views.config_errors({**cfg, "skill_version": value}) if "skill_version" in e]
                self.assertEqual(not bad, ok)

    def test_version_compare_uses_numbers_and_treats_junk_as_behind(self):
        (self.root / "pmo").mkdir()
        for value, want in (("1.3.0", 0), ("1.10.0", 1), ("1.2.9", -1), ("x", -1), ("", -1), (None, -1)):
            with self.subTest(value=value), mock.patch.object(pc, "skill_version", return_value="1.3.0"):
                self.cfg.write_text(f"schema_version: 2\nskill_version: {value!r}\n".replace("None", "null"), encoding="utf-8")
                self.assertEqual(pc.version_cmp(self.root), want)

    def test_set_skill_version_edits_one_line_and_keeps_crlf(self):
        (self.root / "pmo").mkdir()
        self.cfg.write_bytes(b"schema_version: 2\r\nproject:\r\n  name: X\r\n")
        pc.set_skill_version(self.root)
        self.assertEqual(self.cfg.read_bytes(), f'schema_version: 2\r\nskill_version: "{self.version}"\r\nproject:\r\n  name: X\r\n'.encode())
        self.cfg.write_bytes(self.cfg.read_bytes().replace(self.version.encode(), b"0.0.1"))
        pc.set_skill_version(self.root)
        self.assertEqual(self.cfg.read_text(encoding="utf-8").count("skill_version"), 1)
        self.assertIn(self.version, self.cfg.read_text(encoding="utf-8"))

    def test_set_skill_version_leaves_a_flow_map_config_alone(self):
        (self.root / "pmo").mkdir()
        self.cfg.write_text("{schema_version: 2, project: {name: X}}\n", encoding="utf-8")
        self.assertFalse(pc.set_skill_version(self.root))
        self.assertEqual(self.cfg.read_text(encoding="utf-8"), "{schema_version: 2, project: {name: X}}\n")

    def test_update_fails_when_skill_version_cannot_be_written(self):
        self.old_project()
        self.cfg.write_text("{schema_version: 2, project: {name: Demo, manager: null}}\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 2, out + err)
        self.assertIn("by hand", err)
        self.assertNotIn("skill_version", self.cfg.read_text(encoding="utf-8"))

    def test_rerun_after_a_failed_migration_finishes_the_update(self):
        self.schema_1()
        (self.root / "pmo/registers/goals.yaml").write_text("goals: []\n", encoding="utf-8")
        self.assertEqual(tool("setup.py", self.root, "--update")[0], 2)
        (self.root / "pmo/registers/goals.yaml").unlink()
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(pc.load_config(self.root)["schema_version"], 2)
        self.assertEqual(pc.version_cmp(self.root), 0)

    def test_invalid_registers_stop_the_update_before_skill_version_and_a_rerun_finishes(self):
        self.old_project()
        tasks = self.root / "pmo/registers/tasks.yaml"
        good = tasks.read_text(encoding="utf-8")
        tasks.write_text("tasks:\n  - {id: T-001, title: x, bogus_field: 1}\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root, "--update", "--dry-run")
        self.assertEqual(code, 1, out + err)
        self.assertIn("would stop at the views", out)
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 1, out + err)
        self.assertEqual(pc.version_cmp(self.root), -1)
        self.assertNotIn("skill_version", self.cfg.read_text(encoding="utf-8"))
        tasks.write_text(good, encoding="utf-8")
        self.assertEqual(tool("setup.py", self.root, "--update")[0], 0)
        self.assertEqual(pc.version_cmp(self.root), 0)

    def test_dry_run_on_a_schema_1_project_writes_nothing(self):
        self.schema_1()
        before = tree(self.root)
        code, out, err = tool("setup.py", self.root, "--update", "--dry-run")
        self.assertEqual(code, 0, out + err)
        self.assertIn("run: scripts/migrate/0001_pad_ids.py", out)
        self.assertEqual(tree(self.root), before)

    def test_renumber_and_launcher_runs_do_not_trigger_the_update_step(self):
        self.old_project()
        self.assertEqual(tool("renumber.py", self.root)[0], 0)
        self.assertEqual(tool("setup.py", self.root, "--launcher")[0], 0)
        self.assertFalse((self.root / "pmo/inbox").exists())
        self.assertNotIn("skill_version", self.cfg.read_text(encoding="utf-8"))

    def test_render_lists_old_quoting_as_pending(self):
        shutil.copytree(REPO / "tests/fixtures/acme", self.root, dirs_exist_ok=True)  # Acme's registers use the old quoting
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8").replace(f'skill_version: "{self.version}"\n', ""), encoding="utf-8")
        tool("setup.py", self.root, "--launcher")
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("use old quoting", out)
        self.assertNotIn("skill_version", self.cfg.read_text(encoding="utf-8"))

    def test_a_config_error_on_a_behind_project_writes_nothing(self):
        self.old_project()
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8") + "vocab: {bogus: 5}\n", encoding="utf-8")
        before = tree(self.root)
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(tree(self.root), before)

    def test_a_crlf_gitignore_gets_its_missing_line_with_crlf(self):
        (self.root / "pmo").mkdir()
        (self.root / "pmo/.gitignore").write_bytes(b"local/\r\n")
        pc.add_safe_files(self.root)
        self.assertEqual((self.root / "pmo/.gitignore").read_bytes(), b"local/\r\n.me\r\n")

    def test_a_bom_gitignore_with_me_is_kept(self):
        (self.root / "pmo").mkdir()
        (self.root / "pmo/.gitignore").write_bytes(b"\xef\xbb\xbf.me\n")
        verbs = dict((rel, verb) for verb, rel in pc.add_safe_files(self.root))
        self.assertEqual(verbs["pmo/.gitignore"], "kept")
        self.assertEqual((self.root / "pmo/.gitignore").read_bytes(), b"\xef\xbb\xbf.me\n")

    def test_update_and_dry_run_with_config_error_exit_2_and_write_nothing(self):
        for bad_line in ("vocab: {bogus: 5}\n", "unknown_key: 1\n", "skill_version: 3\n"):
            with self.subTest(bad_line=bad_line):
                proj = self.root.parent / f"cfg-{abs(hash(bad_line))}"
                proj.mkdir()
                self.addCleanup(shutil.rmtree, proj, ignore_errors=True)
                tool("setup.py", proj, "--name", "Demo")
                shutil.rmtree(proj / "pmo/inbox")
                (proj / "pmo/.gitignore").unlink()
                cfg = proj / "pmo/config.yaml"
                cfg.write_text(cfg.read_text(encoding="utf-8").replace(f'skill_version: "{self.version}"\n', "") + bad_line, encoding="utf-8")
                (proj / "pmo/bin/pmo").write_text("#!/bin/sh\n# old\n", encoding="utf-8")
                before = tree(proj)
                for args in (("--update", "--dry-run"), ("--update",)):
                    code, out, err = tool("setup.py", proj, *args)
                    self.assertEqual(code, 2, out + err)
                    self.assertNotIn("fix the registers first", out + err)
                    self.assertEqual(tree(proj), before)

    def test_update_rejects_non_map_or_zero_schema_version_or_duplicate_keys(self):
        (self.root / "pmo").mkdir()
        for bad in ("schema_version: 0\n", "- a list\n", "schema_version: 2\nschema_version: 2\n"):
            with self.subTest(bad=bad):
                self.cfg.write_text(bad, encoding="utf-8")
                for args in (("--update", "--dry-run"), ("--update",)):
                    code, out, err = tool("setup.py", self.root, *args)
                    self.assertEqual(code, 2, out + err)

    def test_render_on_behind_project_with_invalid_registers_writes_nothing(self):
        self.old_project()
        (self.root / "pmo/registers/tasks.yaml").write_text("tasks:\n  - {id: T-001, title: x, bogus_field: 1}\n", encoding="utf-8")
        before = tree(self.root)
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 1, out + err)
        self.assertEqual(tree(self.root), before)

    def test_real_update_on_schema_1_does_not_say_counted_before_migrations(self):
        self.schema_1()
        code, dry_out, err = tool("setup.py", self.root, "--update", "--dry-run")
        self.assertEqual(code, 0, dry_out + err)
        self.assertIn("(counted before the migrations)", dry_out)
        code, out, err = tool("setup.py", self.root, "--update")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("(counted before the migrations)", out)

    def test_render_singularizes_one_old_quoting_entry(self):
        self.old_project()
        tool("setup.py", self.root, "--launcher")
        (self.root / "pmo/registers/tasks.yaml").write_text('tasks:\n  - {id: T-001, title: One task, status: not-started}\n', encoding="utf-8")
        code, out, err = tool("render_views.py", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 register entry uses old quoting", out)

    def test_plain_setup_with_broken_config_does_not_leak_requote_stderr(self):
        self.old_project()
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8") + "vocab: {bogus: 5}\n", encoding="utf-8")
        code, out, err = tool("setup.py", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(err, "")

    def test_check_hints_when_behind_with_or_without_stale_views_and_writes_nothing(self):
        self.old_project()  # its catalogue view is stale, so --check fails
        before = tree(self.root)
        code, out, _ = tool("render_views.py", self.root, "--check")
        self.assertEqual(code, 1)
        self.assertIn("pmo/ is behind the skill: run pmo/bin/pmo setup --update --dry-run", out)
        self.assertEqual(tree(self.root), before)
        tool("render_views.py", self.root)  # views current again; still behind (launcher differs)
        before = tree(self.root)
        code, out, _ = tool("render_views.py", self.root, "--check")
        self.assertEqual(code, 0, out)
        self.assertIn("pmo/ is behind the skill", out)
        self.assertEqual(tree(self.root), before)

    def test_check_has_no_hint_when_current(self):
        tool("setup.py", self.root, "--name", "Demo")
        code, out, _ = tool("render_views.py", self.root, "--check")
        self.assertEqual((code, out.strip()), (0, "registers valid, views current"))

    def test_check_hints_on_a_schema_1_project(self):
        self.schema_1()
        self.assertIn("--update --dry-run", tool("render_views.py", self.root, "--check")[1])

    def test_dry_run_with_a_migration_due_reports_a_refused_config(self):
        self.schema_1()
        self.cfg.write_text(self.cfg.read_text(encoding="utf-8") + "vocab: {bogus: 5}\n", encoding="utf-8")
        before = tree(self.root)
        code, out, err = tool("setup.py", self.root, "--update", "--dry-run")
        self.assertEqual(code, 1, out + err)
        self.assertIn("the update may stop here: fix first", out)
        self.assertEqual(tree(self.root), before)


if __name__ == "__main__":
    unittest.main()
