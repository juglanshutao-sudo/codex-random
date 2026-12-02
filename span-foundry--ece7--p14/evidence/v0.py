"""V0: does simultaneous edge contact cancel only its shared section?"""
import json


def union_length(intervals):
    total = 0
    right = None
    for lo, hi in sorted(intervals):
        if right is None or lo >= right:
            total += hi - lo
        elif hi > right:
            total += hi - right
        right = hi if right is None else max(right, hi)
    return total


def measure(rectangles):
    levels = sorted({r[i] for r in rectangles for i in (1, 3)})
    area = horizontal = vertical = 0
    previous = []
    for i, y in enumerate(levels):
        spans = [(x0, x1) for x0, y0, x1, y1 in rectangles if y0 <= y < y1]
        width = union_length(spans)
        horizontal += 2 * union_length(previous + spans) - union_length(previous) - width
        if i + 1 < len(levels):
            height = levels[i + 1] - y
            area += height * width
            # This prototype requires disjoint, separated active spans within each slab.
            vertical += 2 * height * len(spans)
        previous = spans
    return area, horizontal + vertical


if __name__ == "__main__":
    samples = [
        ("partial shared edge", [(0, 0, 3, 2), (1, 2, 4, 3)], (9, 14)),
        ("corner", [(0, 0, 1, 1), (1, 1, 2, 2)], (2, 8)),
        ("sparse translation", [(-10**30, 0, -10**30 + 1, 1), (10**30, 1, 10**30 + 1, 2)], (2, 8)),
    ]
    for name, rects, expected in samples:
        actual = measure(rects)
        assert actual == expected, (name, actual, expected)
        print(json.dumps({"case": name, "area": actual[0], "perimeter": actual[1]}))
