#!/usr/bin/env python3
"""Check a path-complement certificate using literal edge sets and all omitted vertices."""
import argparse
import json
from itertools import combinations
from math import comb
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(doc):
    require(isinstance(doc, dict), "certificate must be a JSON object")
    n = doc["n"]
    require(type(n) is int and 4 <= n <= 128, "n outside certificate range")
    require(doc["construction"] == "complete-minus-spanning-path-v1", "unknown construction")
    vertices = set(range(1, n + 1))
    pairs = set(combinations(sorted(vertices), 2))
    missing = [tuple(edge) for edge in doc["missing_edges"]]
    require(len(missing) == n-1 and set(missing) == {(v, v+1) for v in range(1, n)},
            "deleted edges do not describe the specified spanning path")
    edges = pairs.difference(missing)
    used = {v for edge in edges for v in edge}
    m = len(edges)
    require(len(used) == doc["shadow_size"] == n and m == doc["edge_count"], "incorrect input size")
    # The candidate list is complete only if no n-2 vertices can hold m
    # edges and each optimum exactly fills a support of n-1 vertices.
    require(comb(n - 2, 2) < m == comb(n - 1, 2), "clique classification inapplicable")
    require(doc["minimum_shadow"] == n-1 and doc["excess"] == len(used)-(n-1), "shadow bound")
    lower_bounds = []
    for v in sorted(vertices):
        target = set(combinations(sorted(vertices - {v}), 2))
        lower_bounds.append(len(edges - target))
    require(doc["distance_if_vertex_omitted"] == lower_bounds, "incorrect candidate distance")
    distance = min(lower_bounds)
    require(doc["nearest_distance"] == distance, "incorrect global distance")
    trail = edges.copy()
    for swap in doc["replacements"]:
        old, new = tuple(swap["remove"]), tuple(swap["add"])
        require(old in trail and new in pairs - trail, "invalid replacement")
        trail.remove(old)
        trail.add(new)
    omitted = doc["omitted_vertex"]
    require(omitted in vertices, "unknown omitted vertex")
    endpoint = set(combinations(sorted(vertices - {omitted}), 2))
    require(trail == endpoint and len(doc["replacements"]) == distance, "path not shortest to optimum")
    return {"n": n, "edges": m, "candidate_cliques": n, "excess": 1,
            "minimum_distance": distance, "swaps_replayed": len(doc["replacements"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.certificate.read_text(encoding="utf8")))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"verify_path: {exc}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
