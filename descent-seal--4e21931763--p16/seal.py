"""Descent Seal command line."""
import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from closure import analyze, generators, path
from language import evaluate, program, read_json, require
from replay import verify
from witness import call_detail, diagnose, formula


def save(pathname, document):
    path = Path(pathname)
    handle = NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False)
    try:
        with handle:
            json.dump(document, handle, indent=2)
            handle.write("\n")
        os.replace(handle.name, path)
    finally:
        Path(handle.name).unlink(missing_ok=True)


def display_matrix(source, src, dst, rows, indent="  "):
    left = source["functions"][src]["params"]
    right = source["functions"][dst]["params"]
    fields = ["source"] + list(right)
    values = [fields] + [[p] + list(row) for p, row in zip(left, rows)]
    widths = [max(len(row[i]) for row in values) for i in range(len(fields))]
    for row in values:
        print(indent + "  ".join(s.rjust(w) for s, w in zip(row, widths)))


def main():
    parser = argparse.ArgumentParser(description="Descent Seal | size-change analysis of natural-number tail calls")
    actions = parser.add_subparsers(dest="action", required=True)
    check = actions.add_parser("check", help="compute closure and optionally export a certificate or budget report")
    check.add_argument("source")
    check.add_argument("--budget", type=int, default=2048, help="distinct graph limit (default 2048)")
    check.add_argument("--save", metavar="JSON")
    show = actions.add_parser("explain", help="replay a verified closure matrix step by step")
    show.add_argument("source")
    show.add_argument("certificate")
    show.add_argument("node", type=int)
    probe = actions.add_parser("probe", help="check concrete feasibility of one certified cycle")
    probe.add_argument("source")
    probe.add_argument("certificate")
    probe.add_argument("--node", type=int, help="self-loop graph number (default: failure witness)")
    probe.add_argument("--json", action="store_true", help="emit the diagnostic as JSON")
    run = actions.add_parser("run", help="evaluate one call over natural numbers")
    run.add_argument("source")
    run.add_argument("function")
    run.add_argument("arguments", type=int, nargs="*")
    run.add_argument("--fuel", type=int, default=1000, help="maximum tail calls")
    run.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    source = program(args.source)
    if args.action == "run":
        report = evaluate(source, args.function, args.arguments, args.fuel, args.trace)
        print(json.dumps(report))
        return 3 if report["status"] == "fuel" else 0
    if args.action == "probe":
        cert = read_json(args.certificate)
        verify(source, cert)
        index = cert["witness"] if args.node is None else args.node
        require(index is not None, "select a self-loop using --node")
        entries = list(path(cert, index))
        end = entries[-1][1]
        require(end["from"] == end["to"], "selected matrix is not a self-loop")
        report = diagnose(source, [r["site"] for _, r in entries])
        if args.json:
            print(json.dumps(report))
        else:
            print(f"#{index} | " + " -> ".join(report["path"]))
            for label, key in [("One traversal", "one_lap"), ("Two consecutive traversals", "two_laps")]:
                fact = report[key]
                output = f"feasible from {fact['example']}" if fact["feasible"] else f"impossible: {fact['conflict']}"
                print(f"{label}: {output}")
            if report["fixed_point"] is None:
                print("One-lap fixed point: none. Other paths and longer periods are outside this query.")
            else:
                print(f"Concrete repeating state: {report['entry']}{report['fixed_point']}; one lap replayed.")
        return 0
    if args.action == "explain":
        cert = read_json(args.certificate)
        print(verify(source, cert))
        original = {site: (s, t, m) for site, s, t, m in generators(source, cert["schema"])}
        for index, rec in path(cert, args.node):
            site = rec["site"]
            src, dst, rows = original[site]
            print(f"CALL {site}: {src} -> {dst}")
            _, params, guards, call = call_detail(source, site)
            guard_text = [f"{p}{'>0' if positive else '=0'}" for p, positive in guards]
            print("  guards:", ", ".join(guard_text) or "(none)")
            for target, expr in zip(source["functions"][dst]["params"], call["args"]):
                print(f"  {dst}.{target} <- {formula(expr)}")
            if 0 in call["args"]:
                rule = ("zero is below each positive parameter and <= every natural"
                        if cert["schema"] == "descent-seal/2" else "constants give no arc in schema 1")
                print("  zero rule:", rule)
            display_matrix(source, src, dst, rows)
            print(f"  accumulated #{index}: {rec['from']} -> {rec['to']}")
            display_matrix(source, rec["from"], rec["to"], rec["matrix"], "    ")
        return 0
    cert = analyze(source, args.budget)
    print(f"{cert['status'].upper()} | {len(source['functions'])} functions")
    if args.save:
        require(Path(args.save).resolve() != Path(args.source).resolve(), "output would overwrite source")
        save(args.save, cert)
    if cert["status"] == "budget":
        print(f"Retained {cert['retained']} graphs; limit {args.budget}; {cert['extensions_tried']} extensions tried. Increase --budget to retry.")
        return 3
    print("Rows = caller parameters; columns = callee parameters; < strict, = nonincrease, . unknown")
    print(f"{len(cert['nodes'])} graphs | {len(cert['loops'])} idempotents")
    for site, src, dst, rows in generators(source):
        print(f"CALL {site}: {src} -> {dst}")
        display_matrix(source, src, dst, rows)
    for loop in cert["loops"]:
        i = loop["node"]
        rec = cert["nodes"][i]
        name = rec["from"]
        labels = [source["functions"][name]["params"][j] for j in loop["strict"]]
        print(f"#{i} {name} -> {name} | strict: {', '.join(labels) or '(none)'}")
    if cert["witness"] is not None:
        print("Abstract cycle:", " -> ".join(r["site"] for _, r in path(cert, cert["witness"])))
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
