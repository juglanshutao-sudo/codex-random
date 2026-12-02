"""Secondary exact finite-work analysis and completed-particle certificates."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from math import lcm, sqrt

from model import SINKS, Walk, fixtures, harmonic


def work_oracle(graph, moves):
    """Exact finite-time distribution under uniform independent edge choices."""
    if not 0 <= moves <= 32:
        raise ValueError("choose 0..32 moves for finite-state enumeration")
    p = harmonic(graph)[graph.source]
    # Integer path masses with one common denominator per time slice.
    degree = lcm(*(len(row) for row in graph.edges.values()))
    transitions = {}
    for v, row in graph.edges.items():
        transitions[v] = [(w, count * (degree // len(row))) for w, count in Counter(row).items()]
    states = {(graph.source, 0, 0): 1}
    for _ in range(moves):
        following = defaultdict(int)
        for (v, n, right), mass in states.items():
            for w, weight in transitions[v]:
                hit = w in SINKS
                pos = graph.source if hit else w
                following[pos, n + hit, right + (w == "R")] += mass * weight
        states = following
    total = degree ** moves
    if sum(states.values()) != total:
        raise ArithmeticError("path mass not conserved")
    completed = defaultdict(int)
    bias_mass = mse_mass = Fraction(0)
    for (_, n, right), mass in states.items():
        completed[n] += mass
        if n:
            delta = Fraction(right, n) - p
            bias_mass += mass * delta
            mse_mass += mass * delta ** 2
    valid = total - completed.get(0, 0)
    bias = bias_mass / valid if valid else None
    mse = mse_mass / valid if valid else None
    return dict(graph=graph.name, moves=moves, right_probability=str(p),
                completion_distribution={n: str(Fraction(k, total)) for n, k in sorted(completed.items())},
                zero_probability=str(Fraction(total - valid, total)),
                conditional_bias=str(bias) if valid else None,
                conditional_mse=str(mse) if valid else None,
                bias_decimal=float(bias) if valid else None,
                rmse_decimal=sqrt(float(mse)) if valid else None)


def potentials(graph):
    """Integer-scaled harmonic gradients and their cyclic prefix sums."""
    h = harmonic(graph)
    scale = lcm(*(v.denominator for v in h.values()))
    values = {v: int(value * scale) for v, value in h.items()}
    prefixes = {}
    ordering_free = 0
    for v, row in graph.edges.items():
        prefix = [0]
        for w in row:
            increment = values[w] - values[v]
            prefix.append(prefix[-1] + increment)
            ordering_free += max(increment, 0)
        if prefix.pop() != 0:
            raise ArithmeticError(f"incomplete harmonic lap at {v}")
        prefixes[v] = prefix
    return scale, values, prefixes, ordering_free


def certified_configurations(graph):
    if graph.name in {"clustered", "alternating"}:
        return [("rotor-offset", k) for k in range(64)]
    return [("rotor-zero", 0)] + [("rotor-phase", k) for k in range(32)]


def certificate(graph, chips):
    """Bound all phases analytically; verify the state identity on a finite panel."""
    if not 1 <= chips <= 100000:
        raise ValueError("choose 1..100000 completed particles")
    scale, h, prefixes, ordering_free = potentials(graph)
    spans = {v: max(a) - min(a) for v, a in prefixes.items()}
    bound = sum(spans.values())
    p = h[graph.source]
    largest = -1
    witness = None
    configs = certified_configurations(graph)
    for method, key in configs:
        walk = Walk(graph, method, key)
        start = sum(a[walk.cursor[v]] for v, a in prefixes.items())
        while walk.chips < chips:
            dest = walk.step()
            if dest not in SINKS:
                continue
            current = sum(a[walk.cursor[v]] for v, a in prefixes.items())
            discrepancy = walk.right * scale - walk.chips * p
            if current - start != discrepancy or abs(discrepancy) > bound:
                raise ArithmeticError("rotor discrepancy identity or bound violated")
            if abs(discrepancy) > largest:
                largest = abs(discrepancy)
                witness = dict(method=method, key=key, chips=walk.chips, right=walk.right,
                               signed_discrepancy=str(Fraction(discrepancy, scale)))
    return dict(graph=graph.name, max_chips=chips, tested_configurations=len(configs),
                checked_completions=len(configs) * chips,
                all_phase_count_bound=str(Fraction(bound, scale)),
                order_free_count_bound=str(Fraction(ordering_free, scale)),
                local_spans={v: str(Fraction(s, scale)) for v, s in spans.items()},
                sampled_max_count_error=str(Fraction(largest, scale)), witness=witness)


def main():
    graphs = fixtures()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    oracle = commands.add_parser("oracle", help="exact IID law after a finite number of edge moves")
    oracle.add_argument("graph", choices=graphs)
    oracle.add_argument("--moves", type=int, default=16)
    cert = commands.add_parser("certificate", help="order-aware completed-particle discrepancy certificate")
    cert.add_argument("graph", choices=["all", *graphs])
    cert.add_argument("--chips", type=int, default=509)
    args = parser.parse_args()
    try:
        if args.action == "oracle":
            data = work_oracle(graphs[args.graph], args.moves)
        else:
            selected = graphs.values() if args.graph == "all" else [graphs[args.graph]]
            data = [certificate(g, args.chips) for g in selected]
        print(json.dumps(data, indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
