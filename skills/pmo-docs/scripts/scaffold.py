#!/usr/bin/env python3
"""Scaffold a project template override, custom doc type, stack file or strings file.

Usage:
    python3 scaffold.py (--override TYPE | --doc-type NAME | --stack NAME | --strings CODE) [--apply] [--project DIR]

Default is a dry run: prints the planned path, the file content, and any pmo/config.yaml
snippet to add. Writes nothing until `--apply` is passed. Never overwrites an existing file.

Modes:
    --override TYPE   Copy a shipped default template into `paths.templates`, localized to
                      `languages.draft` (via `localize_template`), with `based_on: TYPE@VER`.
    --doc-type NAME   Create a new template skeleton in `paths.templates` and print the
                      `doc_types` config snippet (with `family:`) to add.
    --stack NAME      Create a stack file in `<paths.playbooks>/stacks/<NAME>.md` (copying
                      a shipped stack file with `based_on` if one exists, else a skeleton
                      with the six standard headings) and print the `technical.stacks` snippet.
    --strings CODE    Create a project strings file (`pmo/i18n/<CODE>.yaml`, or the path in
                      `languages.<CODE>.strings` when set) with `meta:` and every English key
                      (pre-filled from shipped translations when present, else empty), and
                      print the `languages.<CODE>.strings` snippet.

Exit codes: 0 ok, 2 usage error, unsafe name, unknown type, missing strings file for a
non-English override, path outside the project, or a config the skill refuses,
3 target file already exists.
"""
import argparse
import json
import re
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("pmo-docs needs Python 3.10 or newer (this is %d.%d)." % sys.version_info[:2])

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
LANG_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})?$")
YAML_BOOL_CODES = {"y", "n", "yes", "no", "true", "false", "on", "off"}


def _check_slug(name: str, label: str) -> str:
    if not isinstance(name, str) or not SLUG_RE.fullmatch(name):
        raise ValueError(f"{label} `{name}` must be a lowercase slug (letters, digits and hyphens, starting with a letter or digit)")
    return name


def _check_lang(code: str) -> str:
    if not isinstance(code, str) or not LANG_RE.fullmatch(code):
        raise ValueError(f"language code `{code}` must be 2-3 lowercase letters with an optional -region (for example fr or ar-EG)")
    if pc.is_english(code):
        raise ValueError("English (`en`) needs no strings file")
    return code


def _inject_based_on(text: str, based_on: str, after_key: str) -> str:
    """Insert `based_on: <based_on>` into YAML front matter after `after_key` (or at end of front matter)."""
    m = pc.FRONT_MATTER.match(text)
    if not m:
        return f"---\nbased_on: {based_on}\n---\n{text}"
    fm_lines = (m.group(1) or "").splitlines()
    body = text[m.end():]
    out = []
    inserted = False
    for line in fm_lines:
        if re.match(r"^\s*based_on\s*:", line):
            out.append(f"based_on: {based_on}")
            inserted = True
            continue
        out.append(line)
        if not inserted and re.match(rf"^\s*{re.escape(after_key)}\s*:", line):
            out.append(f"based_on: {based_on}")
            inserted = True
    if not inserted:
        out.append(f"based_on: {based_on}")
    return "---\n" + "\n".join(out) + "\n---\n" + body


def _yaml_scalar(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(str(value), ensure_ascii=False)


def _display_title(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


def build_override(root: Path, cfg: dict, doc_type: str) -> tuple[str, str, str | None]:
    """Return (rel_path, content, config_snippet) for --override TYPE."""
    _check_slug(doc_type, "doc type")
    dt = (cfg.get("doc_types") or {}).get(doc_type)
    if not isinstance(dt, dict):
        raise ValueError(f"unknown doc type `{doc_type}` (use --doc-type {doc_type} to create a new one)")
    tpl_name = dt.get("template") or f"{doc_type}.md"
    if "/" in tpl_name or "\\" in tpl_name or ".." in Path(tpl_name).parts:
        raise ValueError(f"unsafe template name `{tpl_name}` for doc type `{doc_type}`")
    default_file = pc.SKILL / "assets" / "templates" / tpl_name
    if not default_file.is_file():
        raise ValueError(f"doc type `{doc_type}` has no shipped default template (`{tpl_name}`)")

    def_fm = pc.split_front_matter(pc.read(default_file))[0] or {}
    expected_type = def_fm.get("type") or default_file.stem
    default_ver = def_fm.get("template_version")
    if not isinstance(default_ver, int) or isinstance(default_ver, bool):
        default_ver = 1

    draft_lang = pc.languages(cfg)["draft"]
    localized = pc.localize_template(cfg, doc_type, draft_lang, root=root)
    content = _inject_based_on(localized, f"{expected_type}@{default_ver}", "template_version")
    rel = f"{cfg['paths']['templates'].rstrip('/')}/{tpl_name}"
    return rel, content, None


def build_doc_type(cfg: dict, name: str) -> tuple[str, str, str]:
    """Return (rel_path, content, config_snippet) for --doc-type NAME."""
    _check_slug(name, "doc type")
    if name in (cfg.get("doc_types") or {}):
        raise ValueError(f"doc type `{name}` already exists in config (use --override {name} to override its template)")
    title = _display_title(name)
    families = (cfg.get("vocab") or {}).get("doc_family") or ["Initiating", "Planning", "Executing", "Monitoring and Controlling", "Closing", "Product"]
    default_family = "Planning" if "Planning" in families else families[0]
    family_list = ", ".join(str(f) for f in families)

    content = (
        "---\n"
        f'title: "{title} - {{{{project}}}}"\n'
        f"type: {name}\n"
        'project: "{{project}}"\n'
        'manager: "{{manager}}"\n'
        "template_version: 1\n"
        "status: draft\n"
        'last_updated: "{{date}}"\n'
        "checks:\n"
        "  - kind: required_cells\n"
        "    section: Details\n"
        "    columns: [Item]\n"
        "---\n"
        "\n"
        "<!-- Reads: -->\n"
        "<!-- Describe what this document covers and where its facts come from. -->\n"
        "\n"
        f"# {title} - {{{{project}}}}\n"
        "\n"
        "## Summary\n"
        "{{Summary}}\n"
        "\n"
        "## Details\n"
        "| Item | Notes |\n"
        "|---|---|\n"
        "| {{item}} | {{notes}} |\n"
        "\n"
        "## Open questions\n"
        "- {{Open question or None}}\n"
    )
    snippet = (
        "doc_types:\n"
        f"  {name}:\n"
        f'    title: "{title}"\n'
        f"    family: {default_family}  # one of: {family_list}\n"
        f"    template: {name}.md\n"
        '    name: "{title}.md"\n'
        "    generated_from: []\n"
        "    generator: null\n"
        '    when: "when needed"\n'
        '    regenerate: "update when facts change"\n'
    )
    rel = f"{cfg['paths']['templates'].rstrip('/')}/{name}.md"
    return rel, content, snippet


def build_stack(cfg: dict, name: str) -> tuple[str, str, str]:
    """Return (rel_path, content, config_snippet) for --stack NAME."""
    _check_slug(name, "stack name")
    playbooks_dir = (cfg.get("paths") or {}).get("playbooks") or "pmo/playbooks"
    rel = f"{playbooks_dir.rstrip('/')}/stacks/{name}.md"

    shipped = pc.SKILL / "references" / "stacks" / f"{name}.md"
    if shipped.is_file():
        raw = pc.read(shipped)
        fm = pc.split_front_matter(raw)[0] or {}
        ver = fm.get("playbook_version")
        if not isinstance(ver, int) or isinstance(ver, bool):
            ver = 1
        content = _inject_based_on(raw, f"stacks/{name}@{ver}", "playbook_version")
    else:
        title = _display_title(name)
        content = (
            "---\n"
            "playbook_version: 1\n"
            "---\n"
            f"Detected by: <marker files or dependency names for {name}>\n"
            "Checked against: <framework version and documentation pages reviewed, YYYY-MM-DD>\n"
            "\n"
            f"# {title}\n"
            "\n"
            f"One-line summary of the {title} stack.\n"
            "\n"
            "## Routes, pages or screens\n"
            "- **Look in:** <route, controller, page or screen files>\n"
            "- **Read:** <route definitions, handlers and HTTP methods, path:line>\n"
            "- **Record as:** the endpoints or screens table of the document being drafted, each with path:line\n"
            "\n"
            "## Data models\n"
            "- **Look in:** <model, schema or migration files>\n"
            "- **Read:** <entity names, fields, relations and status enums>\n"
            "- **Record as:** data models table with entity names, field lists, relations and lifecycle states\n"
            "\n"
            "## Permissions and auth\n"
            "- **Look in:** <auth middleware, guards, policies or permission files>\n"
            "- **Read:** <role checks, guards and policy rules>\n"
            "- **Record as:** permissions entries as proposals (origin: proposed), roles compared with domain.roles\n"
            "\n"
            "## Config and environments\n"
            "- **Look in:** <config files>, .env.example, .env.sample, .env.template\n"
            "- **Read:** <setting and variable names from example files only; stop reading if a value looks like a credential and note it by file and line>\n"
            "- **Record as:** environments entries as proposals, variables as names\n"
            "\n"
            "## Tests\n"
            "- **Look in:** <test folders and test file patterns>\n"
            "- **Read:** <test suites and endpoint or workflow assertions>\n"
            "- **Record as:** tests entries as proposals only when the user asks for them\n"
            "\n"
            "## List the API live\n"
            "- **Ask first:** <command to list routes or export OpenAPI, if the stack has one>\n"
            "- **Without running:** read the routes found above and say the list was read from the code, not run\n"
        )

    existing = list((cfg.get("technical") or {}).get("stacks") or [])
    stacks = existing if name in existing else existing + [name]
    snippet = (
        "technical:\n"
        f"  stacks: [{', '.join(stacks)}]\n"
    )
    return rel, content, snippet


def build_strings(cfg: dict, code: str) -> tuple[str, str, str]:
    """Return (rel_path, content, config_snippet) for --strings CODE."""
    _check_lang(code)
    langs_cfg = cfg.get("languages") if isinstance(cfg.get("languages"), dict) else {}
    lang_block = langs_cfg.get(code) if isinstance(langs_cfg.get(code), dict) else {}
    configured = lang_block.get("strings")
    rel = configured if isinstance(configured, str) and configured.strip() else f"pmo/i18n/{code}.yaml"

    shipped_meta: dict = {}
    shipped_strings: dict[str, str] = {}
    shipped_enums: dict[str, dict[str, str]] = {}
    for p in pc.shipped_i18n_paths(code):
        data = pc._load_i18n_file(p)
        if isinstance(data.get("meta"), dict):
            shipped_meta.update(data["meta"])
        if isinstance(data.get("strings"), dict):
            for k, v in data["strings"].items():
                if isinstance(k, str) and isinstance(v, str):
                    shipped_strings[k] = v
        if isinstance(data.get("enums"), dict):
            for vk, vm in data["enums"].items():
                if isinstance(vm, dict):
                    shipped_enums.setdefault(vk, {}).update({str(ek): str(ev) for ek, ev in vm.items()})

    meta = {
        "label": shipped_meta.get("label", code.split("-", 1)[0].upper()),
        "dir": shipped_meta.get("dir", "ltr"),
    }
    for opt in ("digits", "decimal", "separators"):
        if opt in shipped_meta:
            meta[opt] = shipped_meta[opt]
    meta["complete"] = bool(shipped_meta.get("complete", False))

    all_keys, _ = pc.known_english_keys()
    lines = ["meta:"]
    for mk, mv in meta.items():
        lines.append(f"  {mk}: {_yaml_scalar(mv)}")
    lines.append("")
    lines.append("strings:")
    for key in sorted(all_keys):
        val = shipped_strings.get(key, "")
        lines.append(f"  {_yaml_scalar(key)}: {_yaml_scalar(val)}")

    if shipped_enums:
        lines.append("")
        lines.append("enums:")
        for vk in sorted(shipped_enums):
            lines.append(f"  {vk}:")
            for ek, ev in shipped_enums[vk].items():
                lines.append(f"    {_yaml_scalar(ek)}: {_yaml_scalar(ev)}")

    content = "\n".join(lines) + "\n"
    yaml_code = f'"{code}"' if code.lower() in YAML_BOOL_CODES else code
    snippet = (
        "languages:\n"
        f"  {yaml_code}:\n"
        f"    strings: {rel}\n"
    )
    return rel, content, snippet


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Scaffold a template override, custom doc type, stack file or strings file (dry run by default; --apply writes)."
    )
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--override", metavar="TYPE", help="copy a default template into paths.templates (localized to languages.draft) with based_on")
    mode.add_argument("--doc-type", metavar="NAME", help="create a new template skeleton in paths.templates and print the doc_types config snippet")
    mode.add_argument("--stack", metavar="NAME", help="create a stack file in <paths.playbooks>/stacks/ and print the technical.stacks snippet")
    mode.add_argument("--strings", metavar="CODE", help="create a project strings file with meta: and every English key, and print the languages snippet")
    ap.add_argument("--apply", action="store_true", help="write the scaffolded file (default: dry run)")
    pc.add_project_arg(ap)
    args = ap.parse_args(argv)

    root = Path(args.project).resolve()
    cfg = pc.load_config(root)

    if args.override is not None:
        rel, content, snippet = build_override(root, cfg, args.override)
    elif args.doc_type is not None:
        rel, content, snippet = build_doc_type(cfg, args.doc_type)
    elif args.stack is not None:
        rel, content, snippet = build_stack(cfg, args.stack)
    else:
        rel, content, snippet = build_strings(cfg, args.strings)

    if pc.outside(root, rel):
        print(f"ERROR {rel} must stay inside the project", file=sys.stderr)
        return 2

    if snippet:  # load_yaml refuses a repeated top-level key, so a pasted block must be merged
        key = snippet.split(":", 1)[0]
        snippet = f"# if `{key}:` already exists, merge these lines into it (a repeated key is refused)\n{snippet}"

    target = root / rel
    if target.exists() or target.is_symlink():
        print(f"ERROR {rel} already exists, nothing written", file=sys.stderr)
        return 3

    if args.apply:
        target.parent.mkdir(parents=True, exist_ok=True)
        pc.safe_write(root, rel, content)
        print(f"wrote {rel}")
        if snippet:
            print("\nAdd to pmo/config.yaml:")
            print(snippet, end="")
        return 0

    print("DRY RUN (nothing written; pass --apply to write)")
    print(f"path: {rel}\n")
    print("--- file content ---")
    print(content, end="" if content.endswith("\n") else "\n")
    print("--- end file content ---")
    if snippet:
        print("\n--- add to pmo/config.yaml ---")
        print(snippet, end="" if snippet.endswith("\n") else "\n")
        print("--- end config snippet ---")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
