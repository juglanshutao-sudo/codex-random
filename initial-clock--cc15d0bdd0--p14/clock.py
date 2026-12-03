"""首拍时钟 / Initial Clock. Run 'python3 clock.py demo' for a guided trace."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

from language import Diagnostic, compile_node
from machine import Machine
from causal import explain


EXAMPLES = Path(__file__).resolve().parent / "examples"


def load(source):
    return compile_node(Path(source).read_text(encoding="utf8"))


def render(v):
    if isinstance(v, dict):
        return "⊥[" + ",".join(v["undefined"]) + "]"
    return str(v).lower()


def trace(node, frames, registers, as_json):
    runtime = Machine(node)
    rows = [runtime.step(f) for f in frames]
    names = [*node.inputs, *node.outputs, *node.locals]
    if as_json:
        serial = rows if registers else [{k: v for k, v in row.items() if k != "cells"} for row in rows]
        print(json.dumps({"node": node.name, "ticks": serial}, ensure_ascii=False, indent=2))
    else:
        table = [["tick", *names]]
        for row in rows:
            values = {**row["inputs"], **row["outputs"], **row["locals"]}
            table.append([str(row["tick"]), *(render(values[name]) for name in names)])
        widths = [max(len(cell) for cell in column) for column in zip(*table)]
        for line in table:
            print("  ".join(cell.rjust(w) for cell, w in zip(line, widths)))
        if registers:
            for row in rows:
                print(f"  t={row['tick']}  " + "  ".join(f"pre@{site} {render(cell['read'])} → {render(cell['write'])}"
                                                          for site, cell in row["cells"].items()))
        for row in rows:
            for group in ("outputs", "locals"):
                for name, val in row[group].items():
                    if isinstance(val, dict):
                        print(f"  t={row['tick']} {name}: uninitialized pre from t=0 at " + ", ".join(val["undefined"]))
    return any(isinstance(v, dict) for row in rows for v in row["outputs"].values())


def show_explanation(report):
    for fact in report["facts"]:
        key = f"#{fact['id']} {fact['label']}@{fact['tick']}"
        site = " at " + fact["at"] if "at" in fact else ""
        origin = "; " + fact["origin"] if "origin" in fact else ""
        print(f"{key} = {render(fact['value'])}  [{fact['operation']}{site}{origin}]")
        for edge in fact["dependencies"]:
            print(f"    {edge['role']} → #{edge['fact']}")


def describe(node):
    print(f"{node.name} | schedules (prerequisites first)")
    for phase, order in node.order.items():
        print(f"  {phase:7}  " + " → ".join(order))
    lines = node.source.splitlines()
    for reg in node.registers:
        print(f"  pre@{reg.token.at}  {lines[reg.token.line - 1].strip()}")


def demo():
    print("01 / 遮住显示窗的两拍里，寄存器记下了什么？\n")
    node = load(EXAMPLES / "pickup.lus")
    frames = json.loads((EXAMPLES / "run.json").read_text())
    describe(node)
    trace(node, frames, True, False)
    print("\nt=2 显示 13，它来自上一拍遮住的输入。distance 的反馈取上一拍总量。")
    print("\n02 / 对唱。猜一猜第二拍的两声部。\n")
    trace(load(EXAMPLES / "duet.lus"), [{}] * 5, False, False)
    print("\n03 / 把两个 pre 都拿掉，哪一拍发生环？\n")
    try:
        load(EXAMPLES / "cycle.lus")
    except Diagnostic as exc:
        print(exc)
    print("\n04 / 未初始化值从哪里来，又会走到哪一拍？\n")
    trace(load(EXAMPLES / "holes.lus"), json.loads((EXAMPLES / "holes.json").read_text()), False, False)
    print("\n05 / 指定 y@1，逆向找出缺失读数的来源。\n")
    show_explanation(explain(load(EXAMPLES / "chain.lus"),
                             json.loads((EXAMPLES / "chain.json").read_text()), "y", 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("demo", help="replay five tutorial experiments")
    check = subs.add_parser("check", help="type-check and explain schedules and delay cells")
    check.add_argument("source")
    run = subs.add_parser("run", help="simulate a file of tick objects or an autonomous node")
    why = subs.add_parser("why", help="explain one stream at one tick, including previous samples")
    why.add_argument("--stream", required=True, help="name of an input, output or local")
    why.add_argument("--at", type=int, required=True, help="zero-based tick")
    for cmd in (run, why):
        cmd.add_argument("source")
        cmd.add_argument("--json", action="store_true")
        group = cmd.add_mutually_exclusive_group(required=True)
        group.add_argument("--inputs", metavar="TRACE.json")
        group.add_argument("--ticks", type=int, help="number of ticks for a node without inputs")
    run.add_argument("--registers", action="store_true", help="show each pre cell before and after the tick")
    run.add_argument("--strict", action="store_true", help="exit 1 when a public output is undefined")
    args = parser.parse_args()
    if args.action == "demo":
        demo()
        return 0
    node = load(args.source)
    if args.action == "check":
        describe(node)
        return 0
    if args.inputs:
        frames = json.loads(Path(args.inputs).read_text(encoding="utf8"))
        if not isinstance(frames, list):
            raise Diagnostic("trace must be a JSON array of tick objects")
    else:
        if args.ticks < 0 or node.inputs:
            raise Diagnostic("--ticks needs a nonnegative count and a node without inputs")
        frames = ({} for _ in range(args.ticks))
    if args.action == "why":
        report = explain(node, frames, args.stream, args.at)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            show_explanation(report)
        return 0
    undefined = trace(node, frames, args.registers, args.json)
    return int(args.strict and undefined)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RecursionError) as exc:
        print(f"clock: {exc}", file=sys.stderr)
        sys.exit(2)
