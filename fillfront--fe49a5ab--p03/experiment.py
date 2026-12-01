"""Fixed experiment protocol. Each emitted row is one entire elimination."""

import csv
import json

from graphs import LABELS, family, relabel
from numeric import compare_matrix
from oracle import LIMIT, exact
from symbolic import METHODS, eliminate

CASES = {"tree": (2, 3, 4, 5, 6, 7), "chain": (2, 4, 8, 16),
         "cycle": (4, 6, 12), "grid": (2, 3, 4, 8)}
FIELDS = ("family", "size", "labels", "n", "m", "method", "fill", "peak", "nnz",
          "min_fill", "min_peak", "order", "prediction")


def chain_witness(blocks):
    order = []
    for b in range(blocks):
        order.extend([4*b+1, 4*b+2, 4*b+3, 4*b])
        if b + 1 < blocks:
            order.append(4*blocks+b)
    return order


def check_prediction(name, size, labels, method, r):
    if name == "tree":
        if method == "dynamic":
            return (r.fill, r.peak) == (0, 2)
        if labels == "canonical" and method in ("natural", "static"):
            k = 2**size if method == "natural" else 2**(size-1)
            return (r.fill, r.peak) == ((k-1)**2, k+1)
    if name == "chain" and method == "dynamic":
        return r.fill >= size-1
    return None


def run_study(stream):
    writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for name, sizes in CASES.items():
        for size in sizes:
            base = family(name, size)
            for labels in LABELS:
                graph, ids = relabel(base, labels)
                opt = exact(graph) if graph.n <= LIMIT else None
                orders = {method: method for method in METHODS}
                if name == "chain":
                    orders["clique_witness"] = [ids[v] for v in chain_witness(size)]
                if opt:
                    orders.update({f"opt_{key}": item["order"] for key, item in opt.items()})
                for method, order in orders.items():
                    r = eliminate(graph, order)
                    if r.nnz != graph.n + len(graph.edges) + r.fill:
                        raise RuntimeError("symbolic storage invariant failed")
                    prediction = check_prediction(name, size, labels, method, r)
                    if method == "clique_witness" and (r.fill, r.peak) != (0, 4):
                        raise RuntimeError("constructive zero-fill witness failed")
                    if opt and ((r.fill < opt["fill"]["value"] or r.peak < opt["peak"]["value"])
                                or (method == "opt_fill" and r.fill != opt["fill"]["value"])
                                or (method == "opt_peak" and r.peak != opt["peak"]["value"])):
                        raise RuntimeError("exact optimum and replay disagree")
                    writer.writerow(dict(family=name, size=size, labels=labels, n=graph.n,
                                         m=len(graph.edges), method=method, fill=r.fill, peak=r.peak,
                                         nnz=r.nnz, min_fill=opt["fill"]["value"] if opt else "",
                                         min_peak=opt["peak"]["value"] if opt else "",
                                         order=json.dumps(r.order, separators=(",", ":")),
                                         prediction={True: "supported", False: "refuted", None: ""}[prediction]))

def run_numeric_study(stream):
    """Build I + graph Laplacian and measure exact arithmetic for every order."""
    sizes_by_family = {"tree": (2, 3, 4), "chain": (2, 3, 4),
                       "cycle": (4, 6, 12), "grid": (2, 3, 4)}
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("family", "size", "n", "method", "symbolic_nnz", "exact_nnz"))
    for name, sizes in sizes_by_family.items():
        for size in sizes:
            graph = family(name, size)
            matrix = [[int(i == j) for j in range(graph.n)] for i in range(graph.n)]
            for u, v in graph.edges:
                matrix[u][v] = matrix[v][u] = -1
                matrix[u][u] += 1
                matrix[v][v] += 1
            for method in METHODS:
                result = compare_matrix(matrix, method)
                writer.writerow((name, size, graph.n, method,
                                 result["symbolic_nnz"], result["exact_nnz"]))
