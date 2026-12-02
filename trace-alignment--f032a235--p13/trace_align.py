#!/usr/bin/env python3
"""Align event CSV logs to a weighted place/transition net, verify or explain the results."""
import argparse
import csv
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from checker import verify
from model import Invalid, Net, read_json, read_log, require


def write_report(data, output, inputs):
    if not output:
        json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return
    path = Path(output)
    for src in map(Path, inputs):
        require(not (path.resolve() == src.resolve() or (path.exists() and path.samefile(src))),
                "output aliases a source file")
    temp = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as dest:
            temp = Path(dest.name)
            json.dump(data, dest, ensure_ascii=False, indent=2)
            dest.write("\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def explain(item, events):
    print(f"{item['case']}  {item['status']}  cost={item.get('cost', '—')}")
    if item["status"] != "optimal":
        return
    for number in item["deviations"]:
        s = item["steps"][number - 1]
        if s["kind"] == "log":
            seq, label = s["event"]
            print(f"  step {number}  log only    event {seq} {label!r}  +{s['cost']}")
        else:
            cursor = s["cursor"]
            pos = f"before event {events[cursor][0]}" if cursor < len(events) else "at end of trace"
            print(f"  step {number}  model only  {s['transition']} {s['label']!r}  {pos}  +{s['cost']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("align", "verify", "explain", "alternatives", "check-alternatives"):
        p = sub.add_parser(mode)
        p.add_argument("model", help="model JSON")
        p.add_argument("log", help="event CSV")
        if mode == "align":
            p.add_argument("-o", "--output", help="atomically replace the result file (default: stdout)")
            p.add_argument("--max-states", type=int, default=100000, help="distinct product states per case")
        else:
            p.add_argument("report")
            if mode == "check-alternatives":
                p.add_argument("result")
            if mode in ("alternatives", "check-alternatives"):
                p.add_argument("--case", required=True)
                p.add_argument("--max-states", type=int, default=100000)
    args = parser.parse_args(argv)
    try:
        net = Net(read_json(args.model))
        cases = read_log(args.log)
        if args.mode == "align":
            from search import align
            require(args.max_states > 0, "state limit must be positive")
            results = [align(net, k, events, args.max_states) for k, events in cases.items()]
            report = dict(format="trace-alignment/1", model=net.id, model_sha256=net.hash,
                          places=list(net.places), costs=net.costs, max_states=args.max_states, cases=results)
            write_report(report, args.output, [args.model, args.log])
        else:
            report = read_json(args.report)
            verify(net, cases, report)
            results = report["cases"]
            if args.mode in ("alternatives", "check-alternatives"):
                from ambiguity_check import verify_alternative
                item = next((r for r in results if r["case"] == args.case), None)
                require(item is not None and item["status"] == "optimal", "select an optimal case")
                if args.mode == "check-alternatives":
                    status = verify_alternative(net, cases[args.case], item, read_json(args.result))
                    print(status if status == "incomplete" else f"verified {status}")
                    return 3 if status == "incomplete" else 0
                from ambiguity import find
                result = find(net, cases[args.case], item, args.max_states)
                verify_alternative(net, cases[args.case], item, result)
                write_report(result, None, [])
                return 3 if result["status"] == "budget" else 0
            if args.mode == "explain":
                for item in results:
                    explain(item, cases[item["case"]])
            else:
                counts = [sum(x["status"] == k for x in results) for k in ("optimal", "unreachable", "budget")]
                print("verified optimal={} unreachable={} incomplete={}".format(*counts))
        return 3 if any(x["status"] == "budget" for x in results) else 0
    except (ValueError, OSError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
