"""Audit exported strategies with a graph of all successive pairwise unions."""
import csv
import json
import random
from functools import cache
from itertools import combinations, chain
from pathlib import Path


def normalize(groups):
    return tuple(sorted(tuple(sorted(group)) for group in groups))


@cache
def partitions(size):
    layer = {normalize([(i,) for i in range(size)])}
    result = set(layer)
    for _ in range(size - 1):
        following = set()
        for groups in layer:
            for a, b in combinations(groups, 2):
                following.add(normalize([g for g in groups if g not in (a, b)] + [a + b]))
        result.update(following)
        layer = following
    return result


def pixels(box):
    x0, y0, x1, y1 = box
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


def audit_geometry(rects):
    @cache
    def bounds(group):
        xx, yy, rr, bb = zip(*(rects[i] for i in group))
        return (min(xx), min(yy), max(rr), max(bb))

    @cache
    def size(group):
        return len(pixels(bounds(group)))

    def greedy(penalty):
        groups = normalize([(i,) for i in range(len(rects))])
        while len(groups) > 1:
            options = [(size(tuple(sorted(a + b))) - size(a) - size(b) - penalty, a, b)
                       for a, b in combinations(groups, 2)]
            change, a, b = min(options)
            if change >= 0:
                break
            groups = normalize([g for g in groups if g not in (a, b)] + [a + b])
        return groups

    return bounds, size, greedy


if __name__ == "__main__":
    root = Path.cwd() / "evidence"
    frames = json.loads((root / "frames.json").read_text())["frames"]
    rows = list(csv.DictReader((root / "conditions.csv").read_text().splitlines()))
    counts = {key: 0 for key in ["recorded", "reversed", "sorted_xy"]}
    changed = set()
    hit_frames = set()
    at_boundary = 0
    for item in frames:
        name, rects = item["id"], item["rects"]
        main = name.startswith("seed-")
        if main:
            expected = random.Random(int(name.split("-")[1])).sample(range(64), 6)
            assert rects == [[j%8, j//8, j%8+1, j//8+1] for j in expected]
        bounds, size, greedy = audit_geometry(rects)
        alternatives = {"reversed": audit_geometry(rects[::-1]),
                        "sorted_xy": audit_geometry(sorted(rects))}
        space = partitions(len(rects))
        by_k = {k: min(sum(size(g) for g in p) for p in space if len(p) == k)
                for k in range(1, len(rects)+1)}
        dirty = set.union(*(pixels(box) for box in rects))
        for r in (r for r in rows if r["frame"] == name):
            groups = normalize(json.loads(r["groups"]))
            assert sorted(chain.from_iterable(groups)) == list(range(len(rects)))
            assert len(groups) == int(r["regions"])
            boxes = [bounds(g) for g in groups]
            assert sorted(boxes) == sorted(map(tuple, json.loads(r["boxes"])))
            drawn = [pixels(b) for b in boxes]
            fill = sum(map(len, drawn))
            covered = set.union(*drawn)
            assert dirty <= covered
            penalty = int(r["penalty"])
            cost = fill + len(groups) * penalty
            best, kbest = min((area + k*penalty,k) for k, area in by_k.items())
            vals = [len(dirty),len(covered-dirty),fill-len(covered),fill,cost,cost-best]
            assert vals == [int(r[col]) for col in
                            ("dirty_pixels","clean_pixels","repeat_pixels","fill_pixels","cost","excess_cost")]
            if r["method"] == "exact":
                assert (cost,len(groups)) == (best,kbest)
            if r["method"] == "greedy":
                assert groups == greedy(penalty)
                if main:
                    counts["recorded"] += 100*(cost-best) >= 5*best
                    if 100*(cost-best) >= 5*best:
                        hit_frames.add(name)
                    at_boundary += 100*(cost-best) == 5*best
                    for method, (_,alt_size,alt_greedy) in alternatives.items():
                        other = alt_greedy(penalty)
                        other_cost = sum(alt_size(g) for g in other) + len(other)*penalty
                        counts[method] += 100*(other_cost-best) >= 5*best
                        if cost != other_cost:
                            changed.add((name,penalty))
    print("frames", len(frames), "rows", len(rows), "partitions at n=6,8",len(partitions(6)),len(partitions(8)))
    print("5% hits / 320 by tie ordering", counts)
    print("main frame/penalty pairs with changed greedy cost under either reordering",len(changed))
    print("distinct hit frames",sorted(hit_frames),"cases exactly at 5%",at_boundary)
