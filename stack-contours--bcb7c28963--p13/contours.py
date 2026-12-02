#!/usr/bin/env python3
"""Compile, verify, inspect, and run a Stack Contours expression package."""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from capacity import assess, describe_capacity, node_evidence
from certificate import check_package, verify
from compiler import compile_source
from language import NAME, Problem
from machine import check_budget, execute, inspect_code


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise Problem(f"duplicate JSON field {key!r}")
            obj[key] = value
        return obj
    with open(path, "rb") as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise Problem("JSON file exceeds 1 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def write_package(package, path):
    # Single-line rows keep the maximum-size package within the verifier file limit.
    content = json.dumps(package, ensure_ascii=False, separators=(",", ":")) + "\n"
    if path is None:
        print(content, end="")
        return
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        tmp = stream.name
        try:
            stream.write(content)
            stream.close()
            os.replace(tmp, path)
        finally:
            Path(tmp).unlink(missing_ok=True)


def environment(bindings):
    result = {}
    for item in bindings:
        name, sep, literal = item.partition("=")
        if not sep or not NAME.fullmatch(name) or not re.fullmatch(r"[+-]?[0-9]{1,64}(/[0-9]{1,64})?", literal):
            raise Problem(f"invalid binding {item!r}, expected name=integer or name=p/q")
        if name in result:
            raise Problem(f"duplicate variable {name!r}")
        try:
            result[name] = Fraction(literal)
        except ZeroDivisionError:
            raise Problem(f"zero denominator for variable {name!r}") from None
    return result


def listing(pc, ins, stack):
    print(f"{pc:4}  {' '.join(ins):18} {len(stack):4}  {' '.join(map(str, stack))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    compile_cmd = cmds.add_parser("compile", help="compile source to a self-contained JSON package")
    compile_cmd.add_argument("source")
    compile_cmd.add_argument("-o", "--output")
    for name in ("verify", "explain", "run", "check-code", "capacity"):
        cmd = cmds.add_parser(name, help={
            "verify": "check both witnesses and every lower bound",
            "capacity": "locate first budget excess and certify whether any schedule fits",
            "explain": "show node bounds, selected order and instruction heights",
            "run": "verify and execute a package",
            "check-code": "verify a raw JSON instruction list without any source",
        }[name])
        cmd.add_argument("file")
        if name in ("run", "check-code", "capacity"):
            cmd.add_argument("--budget", type=int, required=name == "capacity", help="maximum operand stack slots")
        if name in ("run", "capacity", "explain"):
            cmd.add_argument("--plan", choices=["left", "optimal"],
                             default=None if name == "explain" else "optimal")
        if name == "capacity":
            cmd.add_argument("--json", action="store_true", help="print a machine-readable budget report")
        if name == "explain":
            cmd.add_argument("--node", type=int, help="inspect a source occurrence in one witness")
        if name == "run":
            cmd.add_argument("--var", action="append", default=[], metavar="NAME=P/Q")
            cmd.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    if getattr(args, "budget", None) is not None and args.budget < 0:
        raise Problem("budget must be nonnegative")
    if args.command == "compile":
        package = compile_source(args.source)
        verify(package)
        write_package(package, args.output)
        return
    package = read_json(args.file)
    if args.command == "check-code":
        heights = inspect_code(package)
        peak = check_budget(heights, args.budget)
        print(f"valid code  instructions={len(heights)}  peak={peak}  final=1")
        return
    nodes, witnesses = check_package(package)
    root = package["proof"][-1]
    if args.command == "capacity":
        report = assess(nodes, package["proof"], witnesses[args.plan], args.plan, args.budget)
        print(json.dumps(report, indent=2) if args.json else describe_capacity(report))
        return 0 if report["fits"] else 1
    if args.command == "run":
        if args.trace:
            print("  pc  instruction        slots  stack (bottom to top)")
        value = execute(package[args.plan], environment(args.var), args.budget,
                        listing if args.trace else None)
        print(f"value={value}  plan={args.plan}  peak={root['min' if args.plan == 'optimal' else 'left']}")
        return
    print(f"verified  nodes={len(nodes)}  left={root['left']}  minimum={root['min']}  saved={root['left'] - root['min']}")
    if args.command == "explain":
        mode = args.plan or "optimal"
        if args.node is not None:
            if not 0 <= args.node < len(nodes):
                raise Problem(f"node must be in 0..{len(nodes)-1}")
            detail = node_evidence(nodes, package["proof"], witnesses[mode], args.node)
            print(f"plan={mode}  node={detail['node']}  offset={detail['offset']}  {detail['instruction']}")
            print(f"children={detail['children']}  child_minima={detail['child_minima']}")
            row = detail["proof"]
            if len(detail["children"]) == 2:
                l, r = detail["child_minima"]
                a, b = (package["proof"][c]["left"] for c in detail["children"])
                print(f"LR=max({l},1+{r})={row['lr']}  RL=max({r},1+{l})={row['rl']}  "
                      f"minimum={row['min']}  fixed-left=max({a},1+{b})={row['left']}")
            elif detail["children"]:
                print(f"in-place unary instruction: minimum={row['min']}  fixed-left={row['left']}")
            else:
                print("leaf: minimum=1  fixed-left=1")
            print(f"actual_first={detail['first']}  pc={detail['pc_start']}..{detail['pc_end']}  "
                  f"entry_slots={detail['entry_slots']}  local_peak={detail['local_peak']}")
            return
        print(f"node offset  operator/operand   children    fixed   LR   RL  min  first[{mode}]")
        for i, (node, row) in enumerate(zip(nodes, package["proof"])):
            first = witnesses[mode].first[i]
            label = (node.op + " " + node.value).strip()
            children = ",".join(map(str, node.children)) or "-"
            print(f"{i:4} {node.offset:6}  {label:17}  {children:8}  {row['left']:5} "
                  f"{row.get('lr', '-'):4} {row.get('rl', '-'):4} {row['min']:4}  {first}")
        for mode in ([args.plan] if args.plan else ["left", "optimal"]):
            print(mode + "  pc  instruction -> height")
            for pc, (inst, h) in enumerate(zip(package[mode], witnesses[mode].heights)):
                print(f"{pc:9}  {' '.join(inst):18} -> {h}")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RecursionError) as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(2)
