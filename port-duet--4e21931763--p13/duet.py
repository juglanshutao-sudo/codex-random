"""Port Duet — inspect, reduce, and replay a linear port graph."""
import argparse
import json
from pathlib import Path
import random
import sys

from diamond import describe_diamond, diamond, verify_diamond
from outputs import save

from netcore import (NetError, component_codes, component_count, digest, fields, insist, integer, normal_net,
                     pairs, read_output, reduce_pair, rulebook)


def read(path):
    def object_pairs(items):
        result = {}
        for name, value in items:
            insist(name not in result, f"duplicate JSON key {name!r}")
            result[name] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=object_pairs)


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def summary(net, symbols, table):
    choices, blocked = pairs(net, table)
    codes, loops = component_codes(net, symbols)
    return dict(nodes=len(net["nodes"]), wires=len(net["wires"]), loops=loops,
                components=len(codes) + loops, active=[list(x) for x in choices],
                blocked=[list(x) for x in blocked], outputs=read_output(net, symbols),
                shape=digest([codes, loops]))


def select(available, plan, schedule, rng, index):
    if index < len(plan):
        pick = tuple(sorted(plan[index]))
        insist(pick in available, f"step {index+1}: requested pair {pick} unavailable; choices {available}")
        return pick
    if schedule == "last":
        return available[-1]
    if schedule == "random":
        return rng.choice(available)
    return available[0]


def change(old, new, chosen, options, table):
    old_wires = {tuple(edge) for edge in old["wires"]}
    new_wires = {tuple(edge) for edge in new["wires"]}
    introduced = new["nodes"].keys() - old["nodes"].keys()
    return dict(choices=[list(p) for p in options], pair=list(chosen),
                rule=sorted(old["nodes"][x] for x in chosen),
                removed={x: old["nodes"][x] for x in chosen},
                created={x: new["nodes"][x] for x in sorted(introduced)},
                cut=[list(e) for e in sorted(old_wires - new_wires)],
                joined=[list(e) for e in sorted(new_wires - old_wires)],
                loops_delta=new["loops"] - old["loops"], after=digest(new),
                components_after=component_count(new), active_after=[list(p) for p in pairs(new, table)[0]])


def run(book, initial, fuel, schedule="first", seed=0, plan=None):
    integer(fuel, "fuel")
    insist(schedule in ("first", "last", "random"), "unknown schedule")
    insist(type(seed) is int, "seed must be an integer")
    plan = [] if plan is None else plan
    insist(isinstance(plan, list) and all(isinstance(p, list) and len(p) == 2
           and all(isinstance(x, str) for x in p) for p in plan), "invalid manual choices")
    symbols, table = rulebook(book)
    net = normal_net(initial, symbols)
    start = net
    rng = random.Random(seed)
    events = []
    while True:
        available, blocked = pairs(net, table)
        if not available:
            status = "stuck" if blocked else "normal"
            break
        if len(events) == fuel:
            status = "fuel"
            break
        picked = select(available, plan, schedule, rng, len(events))
        new = reduce_pair(net, symbols, table, picked, len(events) + 1)
        events.append(change(net, new, picked, available, table))
        net = new
    insist(len(plan) <= len(events), "unused manual choices after halt")
    return dict(format="port-duet/replay-1", book=book, initial=start, fuel=fuel,
                schedule=schedule, seed=seed, plan=plan, events=events, status=status,
                final=net, summary=summary(net, symbols, table))


def replay(trace):
    fields(trace, ("format", "book", "initial", "fuel", "schedule", "seed", "plan", "events",
                   "status", "final", "summary"))
    insist(trace["format"] == "port-duet/replay-1", "unknown trace format")
    actual = run(trace["book"], trace["initial"], trace["fuel"], trace["schedule"],
                 trace["seed"], trace["plan"])
    recorded = trace["events"]
    insist(isinstance(recorded, list), "events must be a list")
    insist(len(recorded) == len(actual["events"]), "trace event count differs")
    for i, (old, new) in enumerate(zip(recorded, actual["events"]), 1):
        insist(digest(old) == digest(new), f"replay mismatch at step {i}")
    insist(digest(trace) == digest(actual), "replay header or outcome differs")
    return actual


def describe(result, steps):
    if steps:
        for i, e in enumerate(result["events"], 1):
            print(f'{i:>3}  {" × ".join(e["pair"])}  [{" × ".join(e["rule"])}]  '
                  f'{len(e["choices"])} available  −{len(e["cut"])} / +{len(e["joined"])} wires'
                  f'  Δloops={e["loops_delta"]:+}')
    s = result["summary"]
    print(f'{result["status"]}  |  {len(result["events"])} interactions  |  '
          f'{s["components"]} components  |  {s["loops"]} closed wires')
    for name, value in s["outputs"].items():
        print(f'  @{name} = {json.dumps(value, ensure_ascii=False)}')
    if s["blocked"]:
        print("  missing rules for " + ", ".join(" × ".join(p) for p in s["blocked"]))
    if result["status"] == "fuel":
        print("  available " + ", ".join(" × ".join(p) for p in s["active"]))


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    inspect = commands.add_parser("inspect", help="validate a system and list its available pairs")
    execute = commands.add_parser("run", help="execute an editable network")
    square = commands.add_parser("diamond", help="check a commuting square for two currently enabled pairs")
    square.add_argument("--pair", nargs=2, action="append", metavar=("A", "B"))
    square.add_argument("--certificate", help="save a portable witness after successful verification")
    checker = commands.add_parser("check-diamond", help="recompute both legs and verify a port bijection")
    checker.add_argument("certificate")
    for p in (inspect, execute, square):
        p.add_argument("book")
        p.add_argument("net")
    execute.add_argument("--fuel", type=int, default=100)
    execute.add_argument("--schedule", choices=("first", "last", "random"), default="first")
    execute.add_argument("--seed", type=int, default=0)
    execute.add_argument("--pick", nargs=2, action="append", default=[], metavar=("NODE_A","NODE_B"))
    execute.add_argument("--steps", action="store_true")
    execute.add_argument("--trace", help="write a self-contained replay")
    execute.add_argument("--save-net", help="write a network suitable for run or inspect")
    verify = commands.add_parser("replay", help="rerun and verify all recorded local edits")
    verify.add_argument("trace")
    verify.add_argument("--steps", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "check-diamond":
        describe_diamond(verify_diamond(read(args.certificate)))
    elif args.cmd == "replay":
        result = replay(read(args.trace))
        print("replay verified")
        describe(result, args.steps)
    else:
        book, net = read(args.book), read(args.net)
        if args.cmd == "diamond":
            report = diamond(book, net, args.pair)
            if report["status"] == "certified":
                save([args.book, args.net], [(args.certificate, report)])
            describe_diamond(report)
            return {"certified": 0, "inapplicable": 3, "counterexample": 4}[report["status"]]
        elif args.cmd == "inspect":
            symbols, table = rulebook(book)
            emit(summary(normal_net(net, symbols), symbols, table))
        else:
            result = run(book, net, args.fuel, args.schedule, args.seed, args.pick)
            save([args.book, args.net], [(args.trace, result), (args.save_net, result["final"])])
            describe(result, args.steps)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except (NetError, ValueError, OSError) as exc:
        print(f"port-duet: {exc}", file=sys.stderr)
        sys.exit(2)
