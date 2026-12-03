"""Command-line entry point for the three-person cake ledger."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from audit import audit
from model import Cake, PEOPLE, encoded, read_json
from protocol import allocate
from pairproof import comparison, render


def describe(event):
    op, person = event["op"], event["actor"]
    if op == "thirds":
        return (f"{person} divides {event['phase']} {event['span']} at {', '.join(event['cuts'])}; "
                f"each of {', '.join(event['ids'])} is worth {event['target']} to {person}.")
    if op == "trim":
        scores = ", ".join(f"{k}={v}" for k, v in event["values"].items())
        report = f"B values {scores}. Highest: {', '.join(event['maximizers'])}."
        if event["piece"] is None:
            return report + " No trim because the highest value is tied."
        runners = [k for k, v in event["values"].items() if k != event["piece"] and v == event["target"]]
        return (f"{report} Next highest: {', '.join(runners)} at value {event['target']}. "
                f"B trims {event['piece']} at {event['cut']}, retaining value {event['target']}.")
    return (f"{person} takes {event['piece']} ({event['rule']}). "
            f"Values {event['values']}; highest {', '.join(event['maximizers'])}.")


def write_certificate(path, contents):
    with NamedTemporaryFile(dir=path.parent, encoding="utf-8", mode="w", delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(contents)
            tmp.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Run and audit the Selfridge–Conway cake protocol.")
    subs = parser.add_subparsers(dest="command", required=True)
    divide = subs.add_parser("divide", help="produce an exact JSON certificate")
    divide.add_argument("input", type=Path)
    divide.add_argument("-o", "--output", type=Path, help="write certificate to this file (default: stdout)")
    for command in ("verify", "replay", "why"):
        p = subs.add_parser(command)
        p.add_argument("input", type=Path)
        p.add_argument("certificate", type=Path)
        if command == "replay":
            p.add_argument("--step", type=int, help="show one numbered event")
        if command == "why":
            p.add_argument("observer", choices=PEOPLE, help="whose valuation to use")
            p.add_argument("rival", choices=PEOPLE, help="whose plate to compare")
            p.add_argument("--json", action="store_true", help="emit a structured pairwise proof")
    args = parser.parse_args()
    try:
        cake = Cake.parse(read_json(args.input))
        if args.command == "divide":
            cert = allocate(cake)
            audit(cake, cert)
            if args.output:
                if args.input.resolve() == args.output.resolve() or (args.output.exists() and args.output.samefile(args.input)):
                    raise ValueError("output would overwrite input")
                write_certificate(args.output, encoded(cert))
            else:
                sys.stdout.write(encoded(cert))
        else:
            cert = read_json(args.certificate)
            result = audit(cake, cert)
            if args.command == "verify":
                print(result)
                return 0
            if args.command == "why":
                proof = comparison(cake, cert, args.observer, args.rival)
                print(encoded(proof).rstrip() if args.json else render(proof))
                return 0
            events = cert["events"]
            if args.step is not None:
                if not 1 <= args.step <= len(events):
                    raise ValueError(f"step must be in 1..{len(events)}")
                print(f"{args.step:2}. " + describe(events[args.step - 1]))
                return 0
            for n, e in enumerate(events, 1):
                print(f"{n:2}. " + describe(e))
            print("\nObserver  A owns   B owns   C owns")
            for p in PEOPLE:
                print(f"  {p}       " + "  ".join(f"{cert['values'][p][q]:>7}" for q in PEOPLE))
            for p in PEOPLE:
                print(p, "holds", ", ".join(f"{r['id']} [{', '.join(r['span'])}]" for r in cert["allocation"][p]))
    except (ValueError, OSError) as exc:
        print("error:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
