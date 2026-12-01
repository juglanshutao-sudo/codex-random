"""Independent direct geometry. Does not import the candidate graph or solver code."""
from itertools import combinations, product


def box(f, corner):
    offsets = {"NE": (0, 0), "NW": (-f.w, 0), "SW": (-f.w, -f.h), "SE": (0, -f.h)}
    dx, dy = offsets[corner]
    return (f.x + dx, f.y + dy, f.x + dx + f.w, f.y + dy + f.h)


def legal(case, f, corner):
    l, b, r, t = box(f, corner)
    return (0 <= l <= r <= case.width and 0 <= b <= t <= case.height and
            all(p.x <= l or p.x >= r or p.y <= b or p.y >= t for p in case.features))


def separated(a, b):
    return max(a[0], b[0]) >= min(a[2], b[2]) or max(a[1], b[1]) >= min(a[3], b[3])


def validate(case, pairs):
    features = {p.i: p for p in case.features}
    if len({i for i, _ in pairs}) != len(pairs):
        raise ValueError("Multiple labels on one point")
    boxes = []
    for i, corner in pairs:
        if i not in features or corner not in features[i].corners or not legal(case, features[i], corner):
            raise ValueError(f"Illegal position {(i, corner)}")
        boxes.append(box(features[i], corner))
    if any(not separated(a, b) for a, b in combinations(boxes, 2)):
        raise ValueError("Positive-area label overlap")


def direct_optimum(case):
    domains = [[None] + [box(f, c) for c in f.corners if legal(case, f, c)] for f in case.features]
    best = 0
    for layout in product(*domains):
        boxes = [b for b in layout if b is not None]
        if len(boxes) > best and all(separated(a, b) for a, b in combinations(boxes, 2)):
            best = len(boxes)
    return best
