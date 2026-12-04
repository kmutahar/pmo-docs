#!/usr/bin/env python3
"""Write the registers as CSV views (one file per register).

    python3 export.py --csv [--project DIR] [--register NAME] [--out DIR]

Registers stay the source of truth; the CSV files are read-only views. One file is
written per register that exists, named after the register (`tasks.csv`). Fields are
taken from `registers.<name>.fields`, in that order; list and map values are joined
with `; `. Files are UTF-8 with a BOM so a spreadsheet shows non-ASCII text. The
script records the files it writes in a `.generated` manifest and only ever
overwrites or removes files listed there, so a hand-made file in the output folder
is left alone. The output folder defaults to `paths.exports` (default `pmo/exports`)
and must stay inside the project.

Exit codes: 0 views written, 1 register validation errors, 2 usage, missing project
folder, a path outside the project, or an unwritable output folder.
"""
import argparse
import csv
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmo_common as pc  # noqa: E402
import render_views  # noqa: E402

MANIFEST = ".generated"


def output_dir(root, cfg, out):
    """Relative output folder from --out or paths.exports, checked to stay inside the project."""
    rel = out if out is not None else cfg["paths"]["exports"]
    pc.check_inside(root, rel)
    return rel


def csv_bytes(spec, entries):
    """One CSV view as UTF-8 bytes with a BOM. `spec` is the register's config map."""
    fields = list(spec.get("fields") or [])
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(fields)
    for entry in entries:
        w.writerow([pc.cell(entry.get(f)) for f in fields])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def read_manifest(folder):
    """File names this script generated, from `.generated`; an absent or bad file means none."""
    try:
        text = pc.read(folder / MANIFEST)
    except (OSError, UnicodeDecodeError):
        return []
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def write_manifest(folder, names):
    pc.write(folder / MANIFEST, "".join(f"{n}\n" for n in names))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pc.add_project_arg(ap)
    ap.add_argument("--csv", action="store_true", help="write one CSV file per register")
    ap.add_argument("--register", help="only this register (default: all registers that exist)")
    ap.add_argument("--out", help="output folder relative to the project (default: paths.exports)")
    args = ap.parse_args(argv)
    if not args.csv:
        ap.error("--csv is required (nothing is written without an explicit mode)")
    if not Path(args.project).is_dir():
        ap.error(f"project folder not found: {args.project}")
    root = args.project
    cfg = pc.load_config(root)
    if bad := render_views.config_errors(cfg, root=root):
        print("\n".join("ERROR " + e for e in bad))
        return 2
    if args.register is not None and args.register not in cfg["registers"]:
        ap.error(f"unknown register: {args.register}")
    rel = output_dir(root, cfg, args.out)
    folder = Path(root) / rel

    data, errors = render_views.read_registers(root, cfg)
    errors += render_views.validate(data, cfg, root=root)
    if errors:
        for e in errors:
            print("ERROR", e)
        return 1

    names = [n for n in cfg["registers"] if n in data]
    if args.register is not None:
        names = [args.register] if args.register in data else []
    outputs = {}
    for name in names:
        outputs[f"{name}.csv"] = csv_bytes(cfg["registers"][name], data[name])

    old = read_manifest(folder)
    if args.register is not None:  # keep the manifest entries for the other registers
        keep = [n for n in old if n != f"{args.register}.csv"]
    else:
        keep = []
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"ERROR cannot write the export folder {rel}: {e}", file=sys.stderr)
        return 2
    for n in old:
        if n not in outputs and n not in keep:
            try:
                (folder / n).unlink(missing_ok=True)
            except OSError as e:
                print(f"ERROR cannot remove {rel}/{n}: {e}", file=sys.stderr)
                return 2
    for n, content in outputs.items():
        try:
            pc.check_inside(root, f"{rel}/{n}")
            (folder / n).write_bytes(content)
        except OSError as e:
            print(f"ERROR cannot write {rel}/{n}: {e}", file=sys.stderr)
            return 2
    write_manifest(folder, keep + sorted(outputs))
    print(f"wrote {len(outputs)} CSV views to {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(pc.run(main))
