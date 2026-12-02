"""Compile an author-editable mask and tile inventory to a print-and-solve bundle."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

from audit import audit_bundle
from engine import parse, solve
from print_sheet import sheet
from source_io import load_json


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)+"\n"


def compile_bundle(args):
    source = load_json(args.source.read_text(encoding="utf-8"))
    puzzle = parse(source)
    out = args.out
    if out.exists() or out.is_symlink():
        raise ValueError(f"output already exists: {out}; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".orbit-") as tmp:
        stage = Path(tmp)/"bundle"
        stage.mkdir()
        first = None
        with (stage/"solutions.jsonl").open("w", encoding="utf-8") as witnesses:
            def emit(witness):
                nonlocal first
                if first is None:
                    first = witness
                print(json.dumps(witness, separators=(",",":")), file=witnesses)
            limits = {k:getattr(args,k) for k in ("max_nodes","max_solutions","timeout")}
            report = solve(puzzle, emit, **limits)
        saved = dump(source)
        report.update(schema="orbitcover-certificate/1", limits=limits,
                      source_sha256=hashlib.sha256(saved.encode()).hexdigest())
        (stage/"source.json").write_text(saved, encoding="utf-8")
        (stage/"certificate.json").write_text(dump(report), encoding="utf-8")
        (stage/"puzzle.svg").write_text(sheet(puzzle), encoding="utf-8")
        if first is not None:
            (stage/"solution.svg").write_text(sheet(puzzle,first), encoding="utf-8")
        stage.rename(out)
    print(f"{report['verdict']} | {report['solution_count']} {'total' if report['exhaustive'] else 'found so far'} | {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    cmd = sub.add_parser("compile",help="enumerate tilings and write a new print bundle")
    cmd.add_argument("source",type=Path)
    cmd.add_argument("--out",type=Path,required=True)
    cmd.add_argument("--max-nodes",type=int)
    cmd.add_argument("--max-solutions",type=int)
    cmd.add_argument("--timeout",type=float,help="solver seconds, including placement generation")
    check = sub.add_parser('audit', help='validate witnesses, classify board symmetries and recount exhaustive bundles')
    check.add_argument('bundle', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'audit':
            print(dump(audit_bundle(args.bundle)), end='')
            return
        if any(v is not None and v < 1 for v in (args.max_nodes, args.max_solutions)):
            raise ValueError("node and solution limits must be positive")
        if args.timeout is not None and (args.timeout < 0 or not math.isfinite(args.timeout)):
            raise ValueError("timeout must be finite and nonnegative")
        compile_bundle(args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"orbitcover: {exc}\n")

if __name__ == "__main__":
    main()
