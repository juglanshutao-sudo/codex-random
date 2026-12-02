#!/usr/bin/env python3
"""Kerf Tree — compile and replay dimensioned guillotine cutting instructions."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from bench import audit, cards, make_tape
from job import integer, load, parse, require
from replay import inspect, verify
from sheetprint import render
from solver import plan


def write(path, content, inputs):
    if path == "-":
        sys.stdout.write(content)
        return
    target = Path(path)
    require(all(target.resolve() != Path(p).resolve() for p in inputs),
            "output would overwrite an input")
    name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
            name = f.name
            f.write(content)
        os.replace(name, target)
    finally:
        if name is not None:
            Path(name).unlink(missing_ok=True)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="cmd", required=True)
    compile_cmd = cmds.add_parser("plan", help="write a plan/decision JSON")
    compile_cmd.add_argument("order")
    compile_cmd.add_argument("--strategy", choices=["auto", "exact"], default="auto")
    compile_cmd.add_argument("--budget", type=int, default=150000, help="maximum exact search work")
    compile_cmd.add_argument("-o", "--output", default="-")
    for name, help_text in (("verify", "independently replay a saved plan"),
                            ("print", "render a verified plan to a printable HTML file"),
                            ("bench", "export per-cut cards or a linear ticket tape"),
                            ("audit", "independently execute a linear ticket tape")):
        cmd = cmds.add_parser(name, help=help_text)
        cmd.add_argument("order")
        cmd.add_argument("certificate", metavar="TAPE" if name == "audit" else "CERTIFICATE")
        if name == "bench":
            cmd.add_argument("--format", choices=["html", "json"], default="html")
        if name in ("print", "bench"):
            cmd.add_argument("-o", "--output", required=True)
    args = cli.parse_args(argv)
    try:
        job = parse(load(args.order))
        if args.cmd == "plan":
            integer(args.budget, "budget", 0, 5_000_000)
            cert = plan(job, args.strategy, args.budget)
            if cert["status"] == "feasible":
                cert["inspection"] = inspect(job, cert["trees"])
            write(args.output, json.dumps(cert, ensure_ascii=False, indent=2) + "\n", [args.order])
            return {"feasible": 0, "infeasible": 3, "unknown": 4}[cert["status"]]
        saved = load(args.certificate)
        if args.cmd == "audit":
            checked = audit(job, saved)
            print(json.dumps({"verified": True, "cuts": len(checked["steps"]), "counts": checked["counts"],
                              "area_mm2": checked["area_mm2"]}, ensure_ascii=False))
            return 0
        report = verify(job, saved)
        if args.cmd == "bench":
            tape = make_tape(job, report)
            checked = audit(job, tape)
            require(checked["area_mm2"] == report["area_mm2"] and checked["counts"] == report["counts"],
                    "bench tape does not reproduce tree ledger")
            content = cards(job, tape, checked) if args.format == "html" else json.dumps(
                tape, ensure_ascii=False, indent=2) + "\n"
            write(args.output, content, [args.order, args.certificate])
            return 0
        if args.cmd == "print":
            write(args.output, render(job, report), [args.order, args.certificate])
        else:
            print(json.dumps({"verified": True, "counts": report["counts"],
                              "area_mm2": report["area_mm2"]}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"kerf: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
