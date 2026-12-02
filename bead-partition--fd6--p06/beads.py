#!/usr/bin/env python3
"""Trace membership and audit partitions in a static GROMACS NDX index."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import islice
from pathlib import Path

from beadcore import Invalid, audit, check_total, expression, gro_count, load_index, selector, valid_name


def nonnegative(text):
    number = int(text)
    if number < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return number


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("ndx", type=Path, help="UTF-8 static index file")
    common.add_argument("--total", type=int, metavar="N", help="number of beads in the whole topology")
    common.add_argument("--gro", type=Path, help="verify total against an entire single-frame GRO record table")
    common.add_argument("--limit", type=nonnegative, default=12, help="maximum examples per witness list (default 12)")
    subs = cli.add_subparsers(dest="command", required=True)
    subs.add_parser("inspect", parents=[common], help="list groups, original entry counts, and duplicate witnesses")
    audit_cmd = subs.add_parser("audit", parents=[common], help="inspect gaps and shared IDs among specified groups")
    audit_cmd.add_argument("--group", action="append", required=True, help='group selector, repeat for each candidate')
    audit_cmd.add_argument("--require-partition", action="store_true", help="exit 1 if any gap or multiple membership exists")
    derive = subs.add_parser("derive", parents=[common], help="evaluate a set expression and optionally export a new index")
    derive.add_argument("--expr", required=True, help='selectors, ~ complement, & AND, - difference, ^ XOR, | OR, parentheses')
    derive.add_argument("--name", default="Derived", help="output group name")
    derive.add_argument("--out", type=Path, help="publish to a new NDX file (existing files are protected)")
    derive.add_argument("--verify-with-gmx", metavar="GMX", help="require native make_ndx to preserve the name and every exported ID before publishing")
    derive.add_argument("--max-export", type=nonnegative, default=1_000_000, help="maximum IDs to enumerate during export")
    derive.add_argument("--trace", action="append", type=int, default=[], metavar="ID", help="explain source membership for an ID, repeatable")
    return cli


def verify_gmx(program, staged_file, name, runs):
    executable = shutil.which(program)
    if executable is None:
        raise Invalid(f"GROMACS executable not found: {program}")
    executable = str(Path(executable).resolve())
    with tempfile.TemporaryDirectory(prefix="bead-gmx-") as scratch:
        src = Path(staged_file).resolve()
        native = Path(scratch) / "roundtrip.ndx"
        # Only this derived group is being replayed. A one-ID synthetic domain
        # suffices for an empty group; for all others provide its largest ID.
        top = runs.bounds[-1] - 1 if runs.bounds else 1
        try:
            proc = subprocess.run([executable, "make_ndx", "-n", str(src), "-natoms", str(top),
                                   "-o", native.name], cwd=scratch, input="q\n", text=True,
                                  capture_output=True, errors="replace", timeout=60)
        except subprocess.TimeoutExpired as exc:
            raise Invalid("native make_ndx did not finish within 60 seconds") from exc
        if proc.returncode or not native.is_file():
            raise Invalid(f"native make_ndx failed (exit {proc.returncode}): {proc.stderr.strip()[-2000:]}")
        with native.open(encoding="utf-8") as replay:
            header = replay.readline().strip()
            match = re.fullmatch(r"\[([^\[\]]+)\]", header)
            observed = match[1].strip() if match else None
            if observed != name:
                raise Invalid(f"native make_ndx changed group name {name!r} to {observed!r}; choose a single-token name")
            expected = runs.ids()
            count = 0
            for line in replay:
                for token in line.split():
                    if not re.fullmatch("[0-9]+", token) or int(token) != next(expected, None):
                        raise Invalid(f"native make_ndx changed membership at output entry {count + 1}")
                    count += 1
            if next(expected, None) is not None:
                raise Invalid(f"native make_ndx ended after {count} entries")
        banner = re.search(r"GROMACS - gmx make_ndx, ([^\s]+)", proc.stderr)
        return {"tool": "gmx make_ndx", "version": banner[1] if banner else "unreported",
                "group": name, "ordered_ids_verified": count}


def export_new(path, name, runs, gmx=None):
    """Publish only a complete file; link creation is exclusive even during races."""
    digest = hashlib.sha256()
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".beads-", suffix=".ndx", delete=False) as file:
            tmp_name = file.name

            def write(line):
                data = (line + "\n").encode("utf-8")
                file.write(data)
                digest.update(data)

            write(f"[ {name} ]")
            ids = runs.ids()
            while row := list(islice(ids, 15)):
                write(" ".join(map(str, row)))
        receipt = {"path": str(path), "sha256": digest.hexdigest()}
        if gmx:
            receipt["native_verification"] = verify_gmx(gmx, tmp_name, name, runs)
        try:
            os.link(tmp_name, path)
        except FileExistsError as exc:
            raise Invalid(f"destination exists: {path}; choose a new path") from exc
    finally:
        if tmp_name is not None:
            os.unlink(tmp_name)
    return receipt


def group_info(g, limit):
    repeated = sorted(bead for bead, lines in g.lines.items() if len(lines) > 1)
    return {**g.label(), "entries": sum(map(len, g.lines.values())), "unique": len(g.lines),
            "repeated_ids": len(repeated), "duplicate_sample": [{"id": k, "lines": g.lines[k]} for k in repeated[:limit]]}


def derive(args, index):
    if not valid_name(args.name):
        raise Invalid("invalid export name; use a nonempty printable name without brackets, semicolon, or surrounding whitespace")
    if args.verify_with_gmx and not args.out:
        raise Invalid("--verify-with-gmx requires --out")
    result, refs = expression(args.expr, index)
    report = {"expression": args.expr, "name": args.name, "source_groups": [g.label() for g in refs],
              "members": len(result), "range_count": len(result.bounds) // 2,
              "range_sample_inclusive": [[a, b - 1] for a, b in islice(result.pairs(), args.limit)]}
    traces = []
    for bead in args.trace:
        if not 1 <= bead <= index.n:
            raise Invalid(f"trace ID {bead} outside 1..{index.n}")
        traces.append({"id": bead, "selected": result.has(bead),
                       "inputs": [{**g.label(), "lines": g.lines.get(bead, [])} for g in refs]})
    report["trace"] = traces
    if args.out:
        if len(result) > args.max_export:
            raise Invalid(f"{len(result)} IDs exceed --max-export {args.max_export}; no output written")
        report["export"] = export_new(args.out, args.name, result, args.verify_with_gmx)
    return report


def run(args):
    if args.total is None and args.gro is None:
        raise Invalid("declare the entire topology with --total N or --gro FILE")
    n = check_total(args.total) if args.total is not None else None
    if args.gro:
        rows = gro_count(args.gro)
        if n is not None and n != rows:
            raise Invalid(f"--total {n} disagrees with GRO count {rows}")
        n = rows
    index = load_index(args.ndx, n)
    base = {"schema": 1, "source": str(args.ndx), "source_sha256": index.sha256, "total": n,
            "domain_source": str(args.gro) if args.gro else "--total", "command": args.command, "sample_limit": args.limit}
    status = 0
    if args.command == "inspect":
        base["groups"] = [group_info(g, args.limit) for g in index.groups]
    elif args.command == "derive":
        base.update(derive(args, index))
    else:
        groups = [selector(s, index) for s in args.group]
        if len(set(g.index for g in groups)) != len(groups):
            raise Invalid("a candidate group was selected more than once")
        base.update(audit(groups, n, args.limit))
        status = int(args.require_partition and not base["exact_partition"])
    return base, status


def main():
    args = parser().parse_args()
    try:
        result, status = run(args)
        print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
        return status
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"beads: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
