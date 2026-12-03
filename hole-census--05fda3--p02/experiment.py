"""Frozen labeled cases. Print every observation and grouped baseline scores."""
import csv
import json
from pathlib import Path
import sys

from census import DomainError, infer, measure


def rect(x, y, w, h):
    return [[x,y], [x+w,y], [x+w,y+h], [x,y+h]]


def example(name):
    data = Path(__file__).parent / "examples" / f"{name}.json"
    return json.loads(data.read_text())["rings"]


def positive_cases():
    return [
        ("square_annulus", 1, example("annulus")),
        ("solid_area_twin", 0, example("area-twin")),
        ("moved_hole", 1, example("annulus-shifted-hole")),
        ("concave_L", 0, [[[0,0],[6,0],[6,2],[2,2],[2,5],[0,5]]]),
        ("oblique_hole", 1, [rect(-4,-4,8,8), [[-2,0],[0,2],[2,0],[0,-2]]]),
        ("two_holes", 2, [rect(0,0,9,7), rect(1,1,2,2), [[6,1],[8,3],[6,5],[4,3]]]),
        ("half_integer", 0, [[[0,0],[3,0],[0,1]]]),
    ]


def negative_cases():
    return [
        ("two_components", example("split-material"), "one outer"),
        ("point_touch", [rect(0,0,6,6), [[0,3],[2,2],[2,4]]], "touch or cross"),
        ("touching_holes", [rect(0,0,8,8), rect(1,1,2,2), rect(3,3,2,2)], "touch or cross"),
        ("edge_touch", [rect(0,0,6,6), rect(0,2,2,2)], "touch or cross"),
        ("crossing_rings", [rect(0,0,6,6), rect(5,3,2,2)], "touch or cross"),
        ("island", [rect(0,0,8,8), rect(1,1,6,6), rect(3,3,1,1)], "nested"),
        ("bow_tie", [[[0,0],[4,4],[0,4],[4,0]]], "self-intersection"),
        ("backtrack", [[[0,0],[4,0],[2,0],[2,2],[0,2]]], "overlap"),
    ]


def variants(rings):
    yield "identity", rings
    yield "translate", [[[x-19,y+7] for x,y in ring] for ring in rings]
    yield "dilate2", [[[2*x,2*y] for x,y in ring] for ring in rings]
    yield "reverse_order_and_winding", [list(reversed(ring)) for ring in reversed(rings)]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["shape","transform","true_h","area","B","I","infer_h","baseline_h"])
    scores = {}
    for name, label, rings in positive_cases():
        for transform, selection in variants(rings):
            m = measure(selection)
            h = infer(m.area, m.boundary, m.interior)
            writer.writerow([name,transform,label,m.area,m.boundary,m.interior,h,0])
            bucket = scores.setdefault(label, [0,0,0])
            bucket[0] += 1
            bucket[1] += (h == label)
            bucket[2] += (label == 0)
    for label, (n, exact, baseline) in sorted(scores.items()):
        print(f"h={label} rows={n} inference_hits={exact} baseline_hits={baseline}", file=sys.stderr)
        if exact != n:
            raise AssertionError("labeled sample rejected inference claim")
    for name, rings, expected in negative_cases():
        try:
            measure(rings)
        except DomainError as err:
            if expected not in str(err):
                raise AssertionError(f"unexpected exclusion reason: {name}: {err}") from err
            print(f"excluded {name}: {err}", file=sys.stderr)
        else:
            raise AssertionError(f"accepted invalid shape: {name}")


if __name__ == "__main__":
    main()
