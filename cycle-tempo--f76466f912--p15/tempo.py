"""Command line entry point for cycle bottleneck analysis."""
import argparse
from fractions import Fraction
import json
import sys
sys.dont_write_bytecode = True

from graph_model import allow_derived_decimal_width, parse_graph, read_json
from bottlenecks import critical_families, edge_budget
from proof import verify, verify_budget
from solver import solve


def ratio(cert):
    return Fraction(cert["mean"]["numerator"], cert["mean"]["denominator"])


def summary(graph, cert):
    by_id = {edge.id: edge for edge in graph.edges}
    cycle = [by_id[k] for k in cert["cycle"]]
    print(f"Period      {ratio(cert)} time units / step")
    print(f"Lower bound {sum(e.weight for e in cycle)} time units over {len(cycle)} steps")
    for e in cycle:
        print(f"  {graph.nodes[e.src]} --[{e.id}, {e.weight:+d}]--> {graph.nodes[e.dst]}")
    print("Upper bound  node potentials (scaled by denominator)")
    for node, h in cert["potential"].items():
        print(f"  {node}: {h}")
    print(verify(graph, cert))


def main():
    cli = argparse.ArgumentParser(description="Find the limiting feedback cycle of a repetitive event graph")
    commands = cli.add_subparsers(dest="command", required=True)
    solve_cli = commands.add_parser("solve", help="print both bounds or export a certificate")
    solve_cli.add_argument("graph", help="JSON file or - for stdin")
    solve_cli.add_argument("--json", action="store_true", help="write a machine-verifiable certificate to stdout")
    compare = commands.add_parser("compare", help="compare a baseline and a temporary edge-weight edit")
    compare.add_argument("graph")
    compare.add_argument("edge_id")
    compare.add_argument("weight", type=int)
    family = commands.add_parser("families", help="list every critical component and its edges")
    family.add_argument("graph")
    family.add_argument("--json", action="store_true")
    budget = commands.add_parser("budget", help="find the sharp delay-increase limit on one edge")
    budget.add_argument("graph")
    budget.add_argument("edge_id")
    budget.add_argument("--json", action="store_true", help="export an independently verifiable threshold")
    args = cli.parse_args()
    try:
        graph = parse_graph(read_json(args.graph))
        allow_derived_decimal_width(graph)
        cert = solve(graph)
        if args.command == "solve":
            if args.json:
                verify(graph, cert)
                print(json.dumps(cert, ensure_ascii=False, indent=2))
            else:
                summary(graph, cert)
        elif args.command == "families":
            report = critical_families(graph, cert)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print(f"Period {ratio(cert)}; {len(report['families'])} critical families")
                for family in report["families"]:
                    print("  Nodes:", ", ".join(family["nodes"]))
                    print("  Critical edges:", ", ".join(family["edges"]))
                print("Tight edges between components:", ", ".join(report["tight_between_components"]) or "(none)")
        elif args.command == "budget":
            report = edge_budget(graph, cert, args.edge_id)
            status = verify_budget(graph, report)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print(f"Baseline period {ratio(cert)}; changing only {args.edge_id}")
                print(f"Allowable increase: {report['headroom']}; absolute limit: {report['weight_limit']}")
                print(f"Last safe integer: {report['max_safe_integer']}")
                print("Threshold witness cycle:", " -> ".join([args.edge_id] + report["return_path"]))
                print(f"At weight {report['first_breaching_integer']} this cycle averages "
                      f"{report['first_breach_witness_mean']} time units / step")
                print(status)
        else:
            changed = graph.changed(args.edge_id, args.weight)
            old = next(e.weight for e in graph.edges if e.id == args.edge_id)
            allow_derived_decimal_width(changed)
            other = solve(changed)
            print(f"BASELINE  {args.edge_id} = {old}")
            summary(graph, cert)
            print(f"\nEDIT      {args.edge_id} = {args.weight}")
            summary(changed, other)
            print(f"\nPeriod change: {ratio(other)-ratio(cert)} time units / step")
    except (ValueError, OSError, RecursionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
