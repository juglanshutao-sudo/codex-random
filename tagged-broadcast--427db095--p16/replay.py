"""Replay a straight-line assembly program; always verify it against an oracle."""
import argparse
import json
from pathlib import Path
from machine import parse, Config, simulate
from oracle import sequential


def row(s):
    ids = lambda values: ",".join(values) or "-"
    bus = " ".join(f"{x['tag']}={x['value']}→"
                   f"{x['dst'] if x['wrote'] else 'skip '+x['dst']}"
                   f" [{ids(x['woke'])}]" for x in s["bus"])
    print(f"{s['cycle']:>3}  {(s['issue'] or s['stall'] or '-'):22} "
          f"{ids(s['start']):8} {ids(s['finish']):8} {ids(s['eligible']):8} {bus or '-'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    for option, default in vars(Config()).items():
        parser.add_argument("--"+option, type=int, default=default)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="emit complete machine-readable trace")
    output.add_argument("--cycle", type=int, help="inspect a single end-of-cycle snapshot")
    args = parser.parse_args()
    try:
        prog, initial = parse(args.program.read_text(encoding="utf-8"))
        run = simulate(prog, initial, Config(args.add, args.mul, args.buses, args.stations))
        final, values = sequential(prog, initial)
        if final != run["final"] or values != run["results"]:
            raise RuntimeError("sequential verification failed")
        run["sequential_check"] = dict(final=final, results=values, matched=True)
        if args.cycle is not None:
            if not run["cycles"]:
                raise ValueError("program executed zero cycles; no cycle to inspect")
            if not 1 <= args.cycle <= run["cycles"]:
                raise ValueError(f"cycle outside completed trace (1..{run['cycles']})")
            print(json.dumps(run["trace"][args.cycle-1], indent=2))
        elif args.json:
            print(json.dumps(run, indent=2))
        else:
            print("clk  issue / stall          start    finish   eligible bus → write [woken operand]")
            for s in run["trace"]:
                row(s)
            print("cycles =", run["cycles"], "| sequential check OK")
            print(" ".join(f"{r}={v}" for r, v in final.items()))
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"replay: {exc}\n")


if __name__ == "__main__":
    main()
