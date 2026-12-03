"""Standalone certificate verifier. No optimization or solver imports."""
import argparse
from fractions import Fraction
from math import gcd
import sys
sys.dont_write_bytecode = True

from graph_model import DataError, allow_derived_decimal_width, fields, parse_graph, read_json


def verify(graph, cert):
    fields(cert, ("format", "graph_sha256", "mean", "cycle", "potential"), "certificate")
    if cert["format"] != "cycle-tempo/1":
        raise DataError("unsupported certificate format")
    if cert["graph_sha256"] != graph.fingerprint():
        raise DataError("graph fingerprint mismatch")
    ratio = cert["mean"]
    fields(ratio, ("numerator", "denominator"), "mean")
    a, b = ratio["numerator"], ratio["denominator"]
    if type(a) is not int or type(b) is not int or b <= 0 or gcd(a, b) != 1:
        raise DataError("mean needs a reduced fraction with positive denominator")
    h = cert["potential"]
    if type(h) is not dict or set(h) != set(graph.nodes) or any(type(x) is not int for x in h.values()):
        raise DataError("potential must give one integer per graph node")
    ids = cert["cycle"]
    if type(ids) is not list or not 0 < len(ids) <= len(graph.nodes):
        raise DataError("cycle must be a nonempty list of at most |V| edge IDs")
    edges = {edge.id: edge for edge in graph.edges}
    cycle = []
    for eid in ids:
        if type(eid) is not str or eid not in edges:
            raise DataError(f"unknown cycle edge: {eid!r}")
        cycle.append(edges[eid])
    if any(e.dst != cycle[(i+1) % len(cycle)].src for i, e in enumerate(cycle)):
        raise DataError("cycle is not a directed closed walk in the given order")
    if len({e.src for e in cycle}) != len(cycle):
        raise DataError("witness repeats a vertex")
    weight = sum(e.weight for e in cycle)
    if b * weight != a * len(cycle):
        raise DataError(f"cycle lower bound {weight}/{len(cycle)} disagrees with claimed mean")
    for e in graph.edges:
        slack = h[graph.nodes[e.dst]] - h[graph.nodes[e.src]] - (b*e.weight - a)
        if slack < 0:
            raise DataError(f"upper bound fails on edge {e.id!r}: scaled slack {slack}")
    return f"VERIFIED mean={Fraction(a,b)} cycle_weight={weight} steps={len(cycle)} inequalities={len(edges)}"


def main():
    cli = argparse.ArgumentParser(description="Independently verify a Cycle Tempo certificate")
    cli.add_argument("graph", help="graph JSON file (or - for stdin)")
    cli.add_argument("certificate", help="certificate JSON file (or - for stdin)")
    args = cli.parse_args()
    try:
        if args.graph == args.certificate == "-":
            raise DataError("only one input can use stdin")
        graph = parse_graph(read_json(args.graph))
        allow_derived_decimal_width(graph)
        print(verify(graph, read_json(args.certificate)))
    except (ValueError, OSError, RecursionError) as error:
        print(f"REJECTED: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
