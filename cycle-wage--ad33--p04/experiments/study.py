"""Compare exact certificates with simple-cycle enumeration and affine weight changes."""
import argparse
import csv
import gzip
import itertools
import json
import platform
import random
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from baseline import enumerate_minimum
from graph_io import Edge, Graph, graph_from_json, read_json
from solve import solve
from verify import check

SEED = 12022026


def make_graph(n, triples):
    return Graph(n, tuple(Edge(str(i), u, v, w) for i, (u, v, w) in enumerate(triples)))


def small_cases():
    for name in ("dag", "multigraph", "near-tie", "backpointer"):
        yield "named", name, graph_from_json(read_json(ROOT / "examples" / (name + ".json")))
    yield "named", "empty", Graph(0, ())
    slots = list(itertools.product(range(3), repeat=2))
    for i, weights in enumerate(itertools.product((None, -1, 2), repeat=9)):
        yield "ternary", str(i), make_graph(3, ((u, v, w) for (u, v), w in zip(slots, weights)
                                                if w is not None))
    for n in range(1, 8):
        for rep in range(100):
            seed = SEED + n * 1000 + rep
            rng = random.Random(seed)
            m = rng.randint(0, min(28, n*n + n))
            triples = [(rng.randrange(n), rng.randrange(n), rng.randint(-30, 30)) for _ in range(m)]
            yield "random", str(seed), make_graph(n, triples)


def fraction_of(cert):
    return Fraction(*cert["mean"]) if cert["status"] == "optimal" else None


def check_small(out, method):
    table = Counter()
    times = defaultdict(lambda: defaultdict(list))
    fields = "family case n m arcs optimum baseline cycles witness translated affine value_ns certificate_ns verify_ns baseline_ns dp_scans dp_updates bf_scans bf_updates".split()
    with gzip.open(out / "raw.csv.gz", "wt", encoding="utf8", newline="") as dest:
        csvout = csv.DictWriter(dest, fieldnames=fields)
        csvout.writeheader()
        for family, tag, graph in small_cases():
            cert, stats = solve(graph, method)
            checked = check(graph, cert)
            t0 = perf_counter_ns()
            ref, count = enumerate_minimum(graph)
            baseline_ns = perf_counter_ns() - t0
            q = fraction_of(cert)
            # Positive rescaling and an integer translation test two invariants at once.
            other = Graph(graph.n, tuple(e._replace(w=3*e.w - 7) for e in graph.edges))
            alt, _ = solve(other, method)
            check(other, alt)
            shifted = fraction_of(alt)
            translated_graph = Graph(graph.n, tuple(e._replace(w=e.w + 13) for e in graph.edges))
            moved, _ = solve(translated_graph, method)
            check(translated_graph, moved)
            translation = fraction_of(moved)
            if (q != ref or shifted != (None if q is None else 3*q - 7)
                    or translation != (None if q is None else q + 13)):
                raise ValueError(f"反例 {family}/{tag} {graph!r} {q=} {ref=} {shifted=} {translation=}")
            row = dict(family=family, case=tag, n=graph.n, m=len(graph.edges),
                       arcs=json.dumps(graph.edges, separators=(",", ":")),
                       optimum=q, baseline=ref, cycles=count,
                       witness=json.dumps(cert.get("cycle", []), separators=(",", ":")),
                       translated=translation, affine=shifted, verify_ns=checked["verify_ns"], baseline_ns=baseline_ns)
            row.update({k: stats[k] for k in fields if k in stats})
            csvout.writerow(row)
            table[family] += 1
            table["acyclic" if q is None else "optimal"] += 1
            for metric in ("value_ns", "certificate_ns", "verify_ns", "baseline_ns"):
                times[family][metric].append(row[metric])
    return dict(cases_by_family_and_status=dict(table),
                median_ns={f: {m: median(data) for m, data in metrics.items()}
                           for f, metrics in times.items()})


def scale(out, method):
    rows = []
    for n in (32, 64, 128, 256):
        rng = random.Random(SEED + n)
        triples = [(u, (u+1) % n, rng.randrange(-100, 101)) for u in range(n)]
        triples.extend((rng.randrange(n), rng.randrange(n), rng.randrange(-100, 101)) for _ in range(3*n))
        graph = make_graph(n, triples)
        for trial in range(3):
            cert, stats = solve(graph, method)
            verified = check(graph, cert)
            rows.append(dict(n=n, m=len(graph.edges), seed=SEED+n, trial=trial, mean=str(fraction_of(cert)),
                             verify_ns=verified["verify_ns"], **stats))
    with (out / "scale.csv").open("w", newline="", encoding="utf8") as fh:
        writer = csv.DictWriter(fh, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="保存原始图、精确基线、比例平移结果和三阶段成本")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--potential-method", choices=("scc", "global"), default="scc")
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    result = check_small(out, args.potential_method)
    scale(out, args.potential_method)
    result.update(potential_method=args.potential_method, python=platform.python_version(), seed=SEED, transformations=["w'=w+13", "w'=3w-7"],
                  mismatches=0, verified_scale_trials=12)
    data = json.dumps(result, indent=2, ensure_ascii=False)
    (out / "summary.json").write_text(data + "\n", encoding="utf8")
    print(data)


if __name__ == "__main__":
    main()
