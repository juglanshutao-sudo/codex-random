"""Rectangle label placement with four corners and positive-area conflicts."""
from dataclasses import asdict, dataclass, field
from itertools import combinations

CORNERS = ("NE", "NW", "SE", "SW")


@dataclass(frozen=True)
class Feature:
    i: int
    x: int
    y: int
    w: int
    h: int
    corners: tuple = CORNERS


@dataclass(frozen=True)
class Map:
    name: str
    width: int
    height: int
    features: tuple

    def __post_init__(self):
        if any(type(k) is not int or k <= 0 for k in (self.width, self.height)):
            raise ValueError("Viewport dimensions must be positive integers")
        if len({f.i for f in self.features}) != len(self.features):
            raise ValueError("Each feature needs a unique ID")
        for f in self.features:
            if any(type(k) is not int for k in (f.i, f.x, f.y, f.w, f.h)):
                raise ValueError("Coordinates, dimensions and feature IDs must be integers")
            if f.w <= 0 or f.h <= 0 or not (0 <= f.x <= self.width and 0 <= f.y <= self.height):
                raise ValueError(f"Invalid dimensions or anchor for feature {f.i}")
            if len(set(f.corners)) != len(f.corners) or not set(f.corners) <= set(CORNERS):
                raise ValueError(f"Invalid corner mask for feature {f.i}")

    def reversed(self):
        return Map(self.name, self.width, self.height, self.features[::-1])

    def record(self):
        return asdict(self)

    @classmethod
    def load(cls, record):
        return cls(record["name"], record["width"], record["height"],
                   tuple(Feature(**f) for f in record["features"]))


@dataclass(frozen=True)
class Candidate:
    i: int
    corner: str
    rect: tuple


@dataclass(frozen=True)
class Graph:
    candidates: tuple
    edges: tuple  # One bit mask of neighbors per candidate.
    groups: tuple  # Candidate indices by feature, in traversal order.


@dataclass
class Solution:
    picks: tuple
    work: dict = field(default_factory=dict)


def rect(f, corner):
    x = f.x if corner[1] == "E" else f.x - f.w
    y = f.y if corner[0] == "N" else f.y - f.h
    return x, y, x + f.w, y + f.h


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def graph(case):
    candidates = []
    groups = {f.i: [] for f in case.features}
    for f in sorted(case.features, key=lambda feat: feat.i):
        for corner in CORNERS:
            if corner not in f.corners:
                continue
            box = rect(f, corner)
            l, b, r, t = box
            if l < 0 or b < 0 or r > case.width or t > case.height:
                continue
            if any(l < p.x < r and b < p.y < t for p in case.features):
                continue
            groups[f.i].append(len(candidates))
            candidates.append(Candidate(f.i, corner, box))
    edges = [0] * len(candidates)
    for i, c in enumerate(candidates):
        for j in range(i):
            d = candidates[j]
            if c.i == d.i or overlaps(c.rect, d.rect):
                edges[i] |= 1 << j
                edges[j] |= 1 << i
    return Graph(tuple(candidates), tuple(edges), tuple(tuple(group) for group in groups.values()))


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def refill(g, selected):
    inserted = probes = 0
    for group in g.groups:
        for v in group:
            probes += 1
            if not (selected & (g.edges[v] | (1 << v))):
                selected |= 1 << v
                inserted += 1
                break
    return selected, inserted, probes


def first_fit(g):
    selected, inserted, probes = refill(g, 0)
    return Solution(tuple(indices(selected)), {"insertions": inserted, "fit_checks": probes})


def low_degree(g):
    active = (1 << len(g.candidates)) - 1
    selected = []
    evaluations = 0
    while active:
        evaluations += active.bit_count()
        v = min(indices(active), key=lambda k: ((active & g.edges[k]).bit_count(), k))
        selected.append(v)
        active &= ~(g.edges[v] | (1 << v))
    return Solution(tuple(sorted(selected)), {"degree_evaluations": evaluations})


def swap_search(g, budget=8):
    selected, inserted, fit_checks = refill(g, 0)
    swaps = probes = tight_checks = 0
    status = "budget"
    while swaps < budget:
        by_blocker = {}
        for v, neighbors in enumerate(g.edges):
            if selected & (1 << v):
                continue
            tight_checks += 1
            blockers = selected & neighbors
            if blockers.bit_count() == 1:
                by_blocker.setdefault(blockers.bit_length() - 1, []).append(v)
        move = None
        for blocker in sorted(by_blocker):
            for a, b in combinations(by_blocker[blocker], 2):
                probes += 1
                if not g.edges[a] & (1 << b):
                    move = blocker, a, b
                    break
            if move:
                break
        if move is None:
            status = "local_optimum"
            break
        blocker, a, b = move
        selected = (selected ^ (1 << blocker)) | (1 << a) | (1 << b)
        selected, added, checks = refill(g, selected)
        inserted += added
        fit_checks += checks
        swaps += 1
    return Solution(tuple(indices(selected)), {"swaps": swaps, "pair_checks": probes,
                    "tight_checks": tight_checks, "fit_checks": fit_checks,
                    "insertions": inserted, "stop": status})


def exact(g):
    """Branch on every available corner and on omission. The bound is admissible."""
    best = ()
    nodes = 0

    def visit(groups, choices):
        nonlocal best, nodes
        nodes += 1
        if len(choices) > len(best):
            best = choices
        if len(choices) + len(groups) <= len(best):
            return
        pivot = min(range(len(groups)), key=lambda i: len(groups[i]))
        group = groups[pivot]
        rest = groups[:pivot] + groups[pivot + 1:]
        for v in group:
            next_groups = []
            for remaining in rest:
                free = tuple(u for u in remaining if not g.edges[v] & (1 << u))
                if free:
                    next_groups.append(free)
            visit(next_groups, choices + (v,))
            if len(best) == len(choices) + len(groups):
                return
        visit(rest, choices)

    visit([group for group in g.groups if group], ())
    return Solution(tuple(sorted(best)), {"nodes": nodes, "stop": "proven"})


SOLVERS = {"first_fit": first_fit, "swap": swap_search, "low_degree": low_degree, "exact": exact}
