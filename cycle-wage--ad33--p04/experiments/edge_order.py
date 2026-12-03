"""Paired global/SCC potential experiments with closed-form independent oracles."""
import argparse
import csv
import hashlib
import json
import platform
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graph_io import Edge, Graph
from solve import solve
from verify import check


def family_graph(family, n, ordering):
    block = {"chain": 1, "blocks8": 8, "ring": n}[family]
    h = [0]
    edges = []
    for v in range(1, n):
        w = -2 if family == "blocks8" and v % block == 0 else -1
        edges.append(Edge(f"step-{v}", v-1, v, w))
        h.append(h[-1] + w)
    if family == "chain":
        edges.append(Edge("terminal-loop", n-1, n-1, 0))
    else:
        for start in range(0, n, block):
            end = min(start + block, n) - 1
            edges.append(Edge(f"close-{start}", end, start, h[start]-h[end]))
    if ordering == "reverse":
        edges.reverse()
    elif ordering == "shuffle":
        random.Random(4100 + n).shuffle(edges)
    return Graph(n, tuple(edges)), h


def fingerprint(value):
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    records = []
    medians = defaultdict(dict)
    with (out / "graphs.jsonl").open("w", encoding="utf8") as gf:
        for family in ("chain", "blocks8", "ring"):
            for n in (16, 64, 256):
                for ordering in ("forward", "reverse", "shuffle"):
                    graph, expected = family_graph(family, n, ordering)
                    input_obj = dict(n=graph.n, edges=[e._asdict() for e in graph.edges])
                    graph_id = fingerprint(input_obj)
                    gf.write(json.dumps(dict(family=family, order=ordering, graph=input_obj,
                                             id=graph_id, expected_potential=expected)) + "\n")
                    paired = {"global": [], "scc": []}
                    for trial in range(4):
                        methods = ("global", "scc") if trial % 2 == 0 else ("scc", "global")
                        digests = set()
                        for method in methods:
                            cert, stats = solve(graph, method)
                            verified = check(graph, cert)
                            # Each cost equals h[v]-h[u]. Shortest value at v is
                            # h[v], attained by the forward chain out of vertex 0.
                            assert cert["mean"] == [0, 1] and cert["potential"] == expected
                            assert all(s == 0 for s in cert["slack"].values())
                            digest = fingerprint(cert)
                            digests.add(digest)
                            row = dict(family=family, n=n, m=len(graph.edges), order=ordering,
                                       trial=trial, first=methods[0], graph_sha256=graph_id,
                                       certificate_sha256=digest, edges_checked=verified["edges_checked"],
                                       verify_ns=verified["verify_ns"], **stats)
                            records.append(row)
                            paired[method].append(row)
                            if n == 256 and ordering == "reverse" and trial == 0 and method == "scc":
                                folder = out / f"{family}-reverse"
                                folder.mkdir(exist_ok=True)
                                for filename, data in (("graph", input_obj), ("certificate", cert)):
                                    (folder / f"{filename}.json").write_text(json.dumps(data) + "\n", encoding="utf8")
                        assert len(digests) == 1
                    for method, tests in paired.items():
                        medians[f"{family}/{n}/{ordering}"][method] = dict(
                            scans=tests[0]["bf_scans"], updates=tests[0]["bf_updates"],
                            median_certificate_ns=median(r["certificate_ns"] for r in tests),
                            median_value_ns=median(r["value_ns"] for r in tests),
                            median_verify_ns=median(r["verify_ns"] for r in tests))
    with (out / "trials.csv").open("w", newline="", encoding="utf8") as dest:
        writer = csv.DictWriter(dest, records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    summary = dict(python=platform.python_version(), graphs=27, solves=len(records),
                   matched_certificate_pairs=len(records)//2, medians=medians)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(f"{len(records)} independently verified certificates; {len(records)//2} paired digests agree")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="比较三类等权图和三种边序上的全图、分量松弛")
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
