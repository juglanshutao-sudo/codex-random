#!/usr/bin/env python3
"""Enumerate uniform families and certify distances to all minimum-shadow families."""
import argparse
import csv
import gzip
import io
import json
import tempfile
from collections import Counter, deque
from dataclasses import dataclass
from itertools import combinations
from math import comb
from pathlib import Path

from path_certificate import path_certificate
from support_distance import from_document


def kk_minimum(n, k, size):
    """Apply the integer Kruskal–Katona binomial expansion."""
    bound = 0
    top = n
    for degree in range(k, 0, -1):
        if size == 0:
            break
        while comb(top, degree) > size:
            top -= 1
        size -= comb(top, degree)
        bound += comb(top, degree - 1)
        top -= 1
    return bound


def bits(mask):
    """Yield powers of two in ascending order."""
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


@dataclass
class Layer:
    n: int
    k: int
    m: int
    members: list
    shadow_sizes: dict
    minimum: int
    optimal: list
    distance: dict
    parent: dict
    direct: dict

    def family(self, mask):
        return [self.members[bit.bit_length() - 1] for bit in bits(mask)]


def explore(n, k, m):
    if not 1 <= k <= n <= 6:
        raise ValueError("choose 1 ≤ k ≤ n ≤ 6")
    members = list(combinations(range(1, n + 1), k))
    width = len(members)
    if not 0 <= m <= width:
        raise ValueError(f"m must lie between 0 and {width}")
    if comb(width, m) > 7000:
        raise ValueError("this layer exceeds the 7,000-family exact-enumeration limit")
    faces = {face: 1 << i for i, face in enumerate(combinations(range(1, n + 1), k - 1))}
    footprints = [sum(faces[s] for s in combinations(member, k - 1)) for member in members]
    shadows = {}
    for indices in combinations(range(width), m):
        family = 0
        shadow = 0
        for index in indices:
            family |= 1 << index
            shadow |= footprints[index]
        shadows[family] = shadow.bit_count()

    minimum = min(shadows.values())
    if minimum != kk_minimum(n, k, m):
        raise ArithmeticError("enumerated minimum and Kruskal–Katona disagree")
    optimal = sorted(f for f, size in shadows.items() if size == minimum)
    queue = deque(optimal)
    distance = dict.fromkeys(optimal, 0)
    parent = {}
    universe = (1 << width) - 1
    while queue:
        family = queue.popleft()
        addable = list(bits(universe ^ family))
        for removed in bits(family):
            remainder = family ^ removed
            for added in addable:
                neighbor = remainder | added
                if neighbor not in distance:
                    distance[neighbor] = distance[family] + 1
                    parent[neighbor] = family
                    queue.append(neighbor)

    # Independent metric: a replacement fixes at most one missing member
    # of G; exchanging arbitrary mismatches attains this bound.
    optimal_set = set(optimal)
    direct = {}
    for family in shadows:
        if family in optimal_set:
            direct[family] = m - (family & family).bit_count()
        else:
            direct[family] = m - max((family & target).bit_count() for target in optimal)
        if direct[family] != distance[family]:
            raise ArithmeticError(f"distance disagreement for mask {family}")
    return Layer(n, k, m, members, shadows, minimum, optimal, distance, parent, direct)


def witness(layer, family):
    path = []
    while True:
        path.append({
            "mask": family, "family": layer.family(family),
            "shadow_size": layer.shadow_sizes[family], "distance": layer.distance[family],
        })
        if family not in layer.parent:
            break
        family = layer.parent[family]
    return path


def describe(layer, excess):
    selected = sorted(f for f, size in layer.shadow_sizes.items() if size == layer.minimum + excess)
    histogram = Counter(layer.distance[f] for f in selected)
    worst = max(selected, key=layer.distance.get) if selected else None
    return dict(n=layer.n, k=layer.k, m=layer.m, families=len(layer.distance),
                minimum_shadow=layer.minimum, optimal_families=len(layer.optimal), excess=excess,
                selected=len(selected), distance_counts=dict(sorted(histogram.items())),
                worst_distance=max(histogram, default=None),
                witness=witness(layer, worst) if worst is not None else None)


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


GRID = [(5, 2, range(11)), (5, 3, range(11)), (6, 2, range(16)), (6, 3, range(1, 5))]


def run_sweep(output):
    """Stage a complete dataset before exposing the requested directory."""
    if output.exists():
        raise ValueError("choose a new output path; the destination already exists")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".shadow-", dir=output.parent) as temporary:
        stage = Path(temporary) / "results"
        stage.mkdir()
        summaries = []
        with (stage / "families.csv.gz").open("wb") as binary:
            # Fixed gzip timestamp and filename make byte-for-byte reruns possible.
            with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
                    raw = csv.writer(stream, lineterminator="\n")
                    raw.writerow(["n", "k", "m", "family_mask", "shadow_size", "excess",
                                  "bfs_distance", "intersection_distance"])
                    for n, k, sizes in GRID:
                        for m in sizes:
                            layer = explore(n, k, m)
                            for family in sorted(layer.shadow_sizes):
                                size = layer.shadow_sizes[family]
                                raw.writerow((n, k, m, family, size, size - layer.minimum,
                                              layer.distance[family], layer.direct[family]))
                            summaries.append(describe(layer, 1))
        with (stage / "layers.csv").open("w", encoding="utf8", newline="") as stream:
            fields = ["n", "k", "m", "families", "minimum_shadow", "optimal_families",
                      "excess", "selected", "worst_distance", "distance_counts"]
            writer = csv.DictWriter(stream, fields, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            for row in summaries:
                writer.writerow(dict(row, distance_counts=json.dumps(row["distance_counts"])))
        (stage / "witnesses.json").write_text(json.dumps(summaries, ensure_ascii=False, indent=2)
                                               + "\n", encoding="utf8")
        stage.rename(output)
    return {"output": str(output), "layers": len(summaries),
            "families_checked": sum(row["families"] for row in summaries),
            "excess_one_families": sum(row["selected"] for row in summaries),
            "empty_slices": sum(row["selected"] == 0 for row in summaries),
            "falsifying_slices": sum((row["worst_distance"] or 0) > 1 for row in summaries)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    single = commands.add_parser("layer", help="inspect one exact finite layer as JSON")
    for param in ("n", "k", "m"):
        single.add_argument(param, type=int)
    single.add_argument("--excess", type=int, default=1, help="shadow excess to select (default 1)")
    single.add_argument("--mask", type=int, help="also replay this labelled family from the raw CSV")
    sweep = commands.add_parser("sweep", help="write the full registered grid and witnesses")
    sweep.add_argument("--output", type=Path, required=True, help="new directory")
    path = commands.add_parser("path", help="certify a spanning-path complement")
    path.add_argument("n", type=int)
    family = commands.add_parser("family", help="certify a JSON family by minimum face supports")
    family.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "family":
            show(from_document(json.loads(args.file.read_text(encoding="utf8"))))
            return
        if args.command == "path":
            show(path_certificate(args.n))
            return
        if args.command == "sweep":
            show(run_sweep(args.output))
            return
        if args.excess < 0:
            raise ValueError("excess must be nonnegative")
        layer = explore(args.n, args.k, args.m)
        result = describe(layer, args.excess)
        if args.mask is not None:
            if args.mask not in layer.shadow_sizes:
                raise ValueError("mask does not encode an m-member family in this layer")
            result["requested_family"] = witness(layer, args.mask)
        show(result)
    except (ValueError, OSError) as error:
        parser.exit(2, f"shadow: {error}\n")


if __name__ == "__main__":
    main()
