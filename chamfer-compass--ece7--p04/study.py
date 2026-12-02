"""Score each shortest-path field against exact, integer squared distances."""
import csv
import gzip
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from metric import MASKS, transform

THRESHOLD = 5.15
RAW_HEADER = ("geometry", "width", "height", "mask", "x", "y", "euclid_sq",
              "second_sq", "ticks", "oracle_sources", "mask_sources", "certified", "relation")


def fixtures(n):
    return {
        "center": [(n//2, n//2)],
        "corner": [(0, 0)],
        "triad": [(n//6, n//5), (4*n//5, n//3), (n//2, 4*n//5)],
        "line": [(n//2, y) for y in range(n)],
    }


def exact_nearest(x, y, sources):
    squared = [(x-a)**2+(y-b)**2 for a, b in sources]
    first = min(squared)
    winners = tuple(i for i, d in enumerate(squared) if d == first)
    second = None
    if len(squared) > 1:
        second = first if len(winners) > 1 else min(d for d in squared if d != first)
    return first, second, winners


def evaluate(width, height, sources, geometry="custom", raw=None):
    if width < 1 or height < 1 or not sources:
        raise ValueError("positive grid dimensions and at least one source required")
    sources = list(dict.fromkeys(sources))
    for x, y in sources:
        if not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"source ({x},{y}) outside grid {width}x{height}")
    oracle = [exact_nearest(x, y, sources) for y in range(height) for x in range(width)]
    return [score(width, height, geometry, sources, oracle, mask, raw)
            for mask in MASKS.values()]


def score(width, height, geometry, sources, oracle, mask, raw):
    field, edges = transform(width, height, sources, mask)
    rel, absolute, scaled = [], [], []
    extrema = {}
    worst = None
    flags = dict(path_mismatches=0, bound_violations=0, threshold_flips=0,
                 unique_with_competitor=0, certified=0, switches=0, added_ties=0,
                 certified_errors=0, euclidean_ties=0, preserved_ties=0,
                 narrowed_ties=0, expanded_ties=0, changed_ties=0)
    scale = mask.minimax_scale
    witness = {}
    low, high = map(math.sqrt, (mask.low_squared, mask.high_squared))
    for i, (squared, second, exact) in enumerate(oracle):
        y, x = divmod(i, width)
        costs = [mask.ticks(x-a, y-b) for a, b in sources]
        best = min(costs)
        ticks = field[i]
        flags["path_mismatches"] += best != ticks
        approximate = tuple(j for j, d in enumerate(costs) if d == best)
        distance = ticks / mask.axis
        if squared:
            target = math.sqrt(squared)
            error = distance/target-1
            rel.append(error)
            absolute.append(abs(distance-target))
            scaled.append(abs(scale*distance/target-1))
            flags["bound_violations"] += not low-1e-12 <= 1+error <= high+1e-12
            if worst is None or abs(error) > worst:
                worst = abs(error)
                extrema = {"x": x, "y": y, "euclid_sq": squared, "ticks": ticks}
            if (distance <= THRESHOLD) != (target <= THRESHOLD):
                flags["threshold_flips"] += 1
        certified = False
        relation = "single-source" if second is None else "euclidean-tie"
        if second is not None and len(exact) == 1:
            flags["unique_with_competitor"] += 1
            certified = mask.certified(squared, second)
            flags["certified"] += certified
            relation = "stable"
            if exact[0] not in approximate:
                relation = "switch"
                flags["switches"] += 1
            elif len(approximate) > 1:
                relation = "added-tie"
                flags["added_ties"] += 1
            if relation != "stable":
                flags["certified_errors"] += certified
                witness.setdefault(relation, {"x": x, "y": y, "oracle": exact, "mask": approximate})
        elif second is not None:
            flags["euclidean_ties"] += 1
            original, estimated = set(exact), set(approximate)
            if estimated == original:
                relation = "preserved-tie"
                flags["preserved_ties"] += 1
            elif estimated < original:
                relation = "narrowed-tie"
                flags["narrowed_ties"] += 1
            elif estimated > original:
                relation = "expanded-tie"
                flags["expanded_ties"] += 1
            else:
                relation = "changed-tie"
                flags["changed_ties"] += 1
            if relation != "preserved-tie":
                witness.setdefault(relation, {"x": x, "y": y, "oracle": exact, "mask": approximate})
        if raw:
            raw.writerow((geometry, width, height, mask.name, x, y, squared, second, ticks,
                          "|".join(map(str, exact)), "|".join(map(str, approximate)),
                          int(certified), relation))
    count = len(rel)
    return {
        "geometry": geometry, "width": width, "height": height, "sources": len(sources),
        "mask": mask.name, "axis_divisor": mask.axis, "neighbors": len(mask.steps()),
        "edge_checks": edges, "non_sources": count, "min_rel": min(rel, default=None),
        "max_rel": max(rel, default=None), "max_abs_rel": worst,
        "mean_rel": math.fsum(rel)/count if count else None,
        "mean_abs_rel": math.fsum(map(abs, rel))/count if count else None,
        "max_abs_px": max(absolute, default=None), "worst_point": extrema or None,
        "minimax_multiplier": scale, "minimax_axis_bias": scale-1,
        "minimax_max_abs_rel": max(scaled, default=None),
        **flags, "assignment_witness": witness,
    }


def write_study(sizes, destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError(f"output already exists: {destination}; choose a new directory")
    if not sizes or len(set(sizes)) != len(sizes) or any(n < 3 or n % 2 == 0 for n in sizes):
        raise ValueError("study sizes must be different odd integers of at least 3")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        results, scenes = [], []
        with (stage / "pixels.csv.gz").open("wb") as binary:
            with gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                    raw = csv.writer(stream)
                    raw.writerow(RAW_HEADER)
                    for n in sizes:
                        for geometry, sources in fixtures(n).items():
                            scenes.append({"width": n, "height": n,
                                           "geometry": geometry, "sources": sources})
                            results.extend(evaluate(n, n, sources, geometry, raw))
        for name, data in (("summary", results), ("scenes", scenes)):
            (stage / f"{name}.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
        with (stage / "directions.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("x", "y", "degrees", *MASKS))
            for y in range(65):
                target = math.hypot(64, y)
                profile = [mask.ticks(64, y)/mask.axis/target-1 for mask in MASKS.values()]
                writer.writerow((64, y, math.degrees(math.atan2(y, 64)), *profile))
        stage.rename(destination)
    return results
