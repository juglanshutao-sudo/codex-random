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


def verify_budget(graph, claim):
    fields(claim, ("format", "baseline", "edge", "headroom", "weight_limit", "max_safe_integer",
                   "first_breaching_integer", "first_breach_witness_mean", "return_path",
                   "distances"), "budget certificate")
    if claim["format"] != "cycle-tempo/budget-1":
        raise DataError("unsupported budget certificate format")
    base = claim["baseline"]
    verify(graph, base)
    by_id = {e.id: e for e in graph.edges}
    if type(claim["edge"]) is not str or claim["edge"] not in by_id:
        raise DataError("budget target is not a graph edge")
    target = by_id[claim["edge"]]
    a, b = base["mean"]["numerator"], base["mean"]["denominator"]
    h = [base["potential"][v] for v in graph.nodes]
    distance = claim["distances"]
    if (type(distance) is not dict or set(distance) != set(graph.nodes)
            or any(type(x) is not int or x < 0 for x in distance.values())):
        raise DataError("distances must give a nonnegative integer per node")
    d = [distance[v] for v in graph.nodes]
    if d[target.dst] != 0:
        raise DataError("return-source distance must be zero")
    for e in graph.edges:
        slack = h[e.dst] - h[e.src] - b*e.weight + a
        if d[e.dst] > d[e.src] + slack:
            raise DataError(f"distance inequality fails on {e.id!r}")

    path = claim["return_path"]
    if type(path) is not list or len(path) >= len(graph.nodes):
        raise DataError("return_path must be a simple path of edge IDs")
    u = target.dst
    seen, weight = {u}, 0
    for eid in path:
        if type(eid) is not str or eid not in by_id:
            raise DataError("unknown return-path edge")
        e = by_id[eid]
        if e.src != u or e.dst in seen or e.id == target.id:
            raise DataError("return path is disconnected or repeats the target/vertex")
        u = e.dst
        seen.add(u)
        weight += e.weight
    if u != target.src:
        raise DataError("return path does not close target edge")
    witness_cost = h[target.src] - h[target.dst] + len(path)*a - b*weight
    if witness_cost != d[target.src]:
        raise DataError("return path does not attain distance bound")
    length = len(path) + 1
    limit = Fraction(a*length, b) - weight
    safe = limit.numerator // limit.denominator
    if (claim["headroom"] != str(limit - target.weight) or claim["weight_limit"] != str(limit)
            or type(claim["max_safe_integer"]) is not int or claim["max_safe_integer"] != safe
            or type(claim["first_breaching_integer"]) is not int
            or claim["first_breaching_integer"] != safe+1):
        raise DataError("reported headroom or threshold disagrees with the proof")
    breach = Fraction(safe + 1 + weight, length)
    if breach <= Fraction(a, b) or claim["first_breach_witness_mean"] != str(breach):
        raise DataError("invalid strict-breach witness mean")
    return f"VERIFIED edge={target.id} limit={limit} first_breach={safe+1} witness_mean={breach}"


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
        claim = read_json(args.certificate)
        if isinstance(claim, dict) and claim.get("format") == "cycle-tempo/budget-1":
            print(verify_budget(graph, claim))
        else:
            print(verify(graph, claim))
    except (ValueError, OSError, RecursionError) as error:
        print(f"REJECTED: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
