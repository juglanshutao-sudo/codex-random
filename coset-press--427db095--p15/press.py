#!/usr/bin/env python3
"""Build, inspect, query and replay a right-coset table."""
import argparse
import json
from pathlib import Path
import sys

from certificate import replay, verify
from model import Enumerator, read_pres, word
from output import publish
from provenance import explain


def pretty(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def render_dot(a):
    lines = ['digraph Schreier {', '  rankdir=LR;', '  node [shape=circle];']
    for i, row in enumerate(a["table"], 1):
        lines.append(f'  {i} [shape={"doublecircle" if i == 1 else "circle"}];')
        for ch in a["presentation"]["generators"]:
            target = row[a["columns"].index(ch)]
            if target is not None:
                lines.append(f'  {i} -> {target} [label="{ch}"];')
            else:
                node = f'u{i}{ch}'
                lines.extend([f'  {node} [shape=plaintext,label="?"];',
                              f'  {i} -> {node} [style=dashed,label="{ch}"];'])
    lines.append('}')
    return "\n".join(lines) + "\n"


def walk(a, text, start):
    if not 1 <= start <= len(a["table"]):
        raise ValueError("start must be a compact row in this table")
    row, steps = start, []
    for pos, ch in enumerate(word(text, a["presentation"]["generators"]), 1):
        dest = a["table"][row-1][a["columns"].index(ch)]
        steps.append(dict(position=pos, source=row, letter=ch, target=dest))
        if dest is None:
            row = None
            break
        row = dest
    member = None
    if start == 1 and row is not None and (row == 1 or a["status"] == "closed"):
        member = row == 1
    return dict(word=text, start=start, steps=steps, end=row, membership_in_H=member,
                table_status=a["status"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="enumerate a .pres file")
    b.add_argument("presentation", type=Path)
    b.add_argument("--limit", type=int, default=256, help="maximum allocated rows, including base and dead rows")
    b.add_argument("--subgroup", nargs="*", metavar="WORD", help="replace all subgroup words; zero words selects {1}")
    b.add_argument("--out", required=True, type=Path, help="self-contained JSON archive")
    b.add_argument("--dot", type=Path, help="labeled graph on compact row numbers")
    for name in ("show", "verify", "walk", "trace", "replay", "explain"):
        cmd = sub.add_parser(name)
        cmd.add_argument("archive", type=Path)
        if name == "walk":
            cmd.add_argument("word")
            cmd.add_argument("--start", type=int, default=1)
        if name == "explain":
            cmd.add_argument("step", type=int, help="event to explain (1-based)")
            cmd.add_argument("--ancestry", action="store_true", help="include definitions and merges cited recursively")
        if name == "trace":
            cmd.add_argument("--start", type=int, default=1, help="first event number (1-based)")
            cmd.add_argument("--count", type=int, help="maximum number of events")
        if name == "replay":
            cmd.add_argument("--step", type=int, help="state after N events (0 is the initial state)")
    args = p.parse_args()
    if args.cmd == "build":
        pres = read_pres(args.presentation)
        if args.subgroup is not None:
            for w in args.subgroup:
                word(w, pres["generators"])
            pres["subgroup"] = args.subgroup
        if args.out.resolve() == args.presentation.resolve() or (args.dot and
                args.dot.resolve() in {args.presentation.resolve(), args.out.resolve()}):
            raise ValueError("input, archive and graph paths must be distinct")
        a = Enumerator(pres, args.limit).run()
        outputs = [(args.out, pretty(a))]
        if args.dot:
            outputs.append((args.dot, render_dot(a)))
        publish(outputs)
        print(pretty({k: a[k] for k in ("status", "index", "first_unknown")}), end="")
        return
    a = json.loads(args.archive.read_text(encoding="utf-8"))
    proof = verify(a)
    if args.cmd == "verify":
        print(f"verified {len(a['trace'])} events; {len(proof.labels)} allocated; {a['status']}")
    elif args.cmd == "show":
        print("row  raw  " + "  ".join(a["columns"]))
        for i, (raw, row) in enumerate(zip(a["live_ids"], a["table"]), 1):
            print(f"{i:>3} {raw:>4}  " + "  ".join(str(x) if x is not None else "?" for x in row))
    elif args.cmd == "walk":
        print(pretty(walk(a, args.word, args.start)), end="")
    elif args.cmd == "trace":
        if args.start < 1 or (args.count is not None and args.count < 0):
            raise ValueError("trace requires a positive start and nonnegative count")
        events = a["trace"][args.start-1:]
        for i, event in enumerate(events[:args.count], args.start):
            if event["op"] == "define":
                print(f"{i:3}  define  {event['source']} · {event['letter']} → {event['new']}")
                continue
            why = event["reason"]
            kind = why["kind"]
            if kind == "column":
                reason = f"same {why['letter']} arrow from raw class {why['source']}"
            else:
                w = a["presentation"][kind][why["number"]]
                reason = f"{kind}[{why['number']+1}] {w} fixes raw row {why['start']}"
            print(f"{i:3}  merge   {event['drop']} = {event['keep']}    {reason}")
    elif args.cmd == "explain":
        print(pretty(explain(a, args.step, args.ancestry)), end="")
    elif args.cmd == "replay":
        ledger = proof if args.step is None else replay(a, args.step)
        print(pretty(ledger.display()), end="")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print(f"coset-press: {error}", file=sys.stderr)
        sys.exit(2)
