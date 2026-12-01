"""Geometry and finite-stock planning for circular segmented bowls. Units: mm."""
from dataclasses import dataclass
from decimal import Decimal
import math
import re
from functools import lru_cache


class PlanError(ValueError):
    pass


class InventoryError(PlanError):
    pass


class SearchLimit(PlanError):
    pass


def number(row, key, *, positive=False, default=None):
    value = row.get(key, default)
    if type(value) not in (int, float) or not (0 <= value <= 50000) or (positive and value == 0):
        raise PlanError(f"{key} requires a finite {'positive' if positive else 'nonnegative'} number <= 50000")
    return float(value)


def label(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,23}", value):
        raise PlanError(f"{key} requires 1..24 letters, digits, dots, dashes or underscores")
    return value


def rows(data, key, maximum, required):
    items = data.get(key)
    if not isinstance(items, list) or not 1 <= len(items) <= maximum:
        raise PlanError(f"provide 1..{maximum} {key}")
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise PlanError(f"{key} entries must be objects")
        extra = set(item) - set(required)
        if extra:
            raise PlanError(f"unknown {key} field(s): {', '.join(sorted(extra))}")
        name = label(item, "id")
        if name in seen:
            raise PlanError(f"duplicate {key} id: {name}")
        seen.add(name)
        yield item


@dataclass(frozen=True)
class Ring:
    id: str
    species: str
    n: int
    outer: float
    inner: float
    height: float
    allowance: float
    phase: float

    @property
    def angle(self):
        return math.pi / self.n

    @property
    def outer_apothem(self):
        return self.outer + self.allowance

    @property
    def hole_radius(self):
        return max(0.0, self.inner - self.allowance)

    @property
    def width(self):
        return self.outer_apothem - self.hole_radius * math.cos(self.angle)

    @property
    def long(self):
        return 2 * self.outer_apothem * math.tan(self.angle)

    @property
    def short(self):
        return 2 * self.hole_radius * math.sin(self.angle)

    def vertices(self):
        outside, inside = [], []
        for i in range(self.n):
            a = math.radians(self.phase) + (2*i-1)*self.angle
            u, v = math.cos(a), math.sin(a)
            radius = self.outer_apothem / math.cos(self.angle)
            outside.append((radius*u, radius*v))
            inside.append((self.hole_radius*u, self.hole_radius*v))
        return [(outside[i], outside[(i+1) % self.n], inside[(i+1) % self.n], inside[i])
                for i in range(self.n)]


@dataclass(frozen=True)
class Board:
    id: str
    species: str
    length: float
    width: float
    thickness: float
    trim: float

    @property
    def capacity(self):
        net = Decimal(str(self.length)) - 2*Decimal(str(self.trim))
        return math.floor(net*1000)

    def fits(self, ring):
        return (self.species == ring.species and self.width >= ring.width
                and self.thickness >= ring.height)


def parse(data):
    if not isinstance(data, dict) or set(data) != {"kerf_mm", "rings", "boards"}:
        raise PlanError("expected kerf_mm, rings and boards")
    kerf = number(data, "kerf_mm")
    rings = []
    for v in rows(data, "rings", 32, "id species segments outer_radius_mm inner_radius_mm height_mm allowance_mm phase_deg".split()):
        n = v.get("segments")
        if type(n) is not int or not 3 <= n <= 128:
            raise PlanError("segments requires an integer in 3..128")
        ri, ro = number(v, "inner_radius_mm"), number(v, "outer_radius_mm", positive=True)
        if ri >= ro:
            raise PlanError("inner_radius_mm must be smaller than outer_radius_mm")
        phase = number(v, "phase_deg", default=0)
        if phase >= 360:
            raise PlanError("phase_deg requires 0 <= phase < 360")
        rings.append(Ring(label(v, "id"), label(v, "species"), n, ro, ri,
                          number(v, "height_mm", positive=True), number(v, "allowance_mm", default=0), phase))
    boards = []
    for v in rows(data, "boards", 48, "id species length_mm width_mm thickness_mm trim_each_end_mm".split()):
        b = Board(label(v, "id"), label(v, "species"), number(v, "length_mm", positive=True),
                  number(v, "width_mm", positive=True), number(v, "thickness_mm", positive=True),
                  number(v, "trim_each_end_mm", default=0))
        if b.trim*2 >= b.length:
            raise PlanError(f"{b.id}: trims exhaust board")
        boards.append(b)
    return kerf, rings, boards


def debit(ring, count, kerf):
    """Square-cut batch, two end wedges, all slanted boundaries and one square crosscut."""
    if not count:
        return 0
    pitch = (ring.long + ring.short)/2
    offset = (ring.long - ring.short)/2
    length = count*pitch + offset + (count+1)*kerf/math.cos(ring.angle) + kerf
    return math.ceil(length*1000)  # consume upwards to integer micrometres


def allocate(rings, boards, kerf, limit=200000):
    costs = {r: [debit(r, n, kerf) for n in range(r.n+1)] for r in rings}
    from bisect import bisect_right
    eligible = {r: [i for i, b in enumerate(boards) if b.fits(r)] for r in rings}
    order = sorted(rings, key=lambda r: (len(eligible[r]), -costs[r][-1], r.id))
    for r in order:
        cap = sum(bisect_right(costs[r], boards[i].capacity)-1 for i in eligible[r])
        if cap < r.n:
            raise InventoryError(f"{r.id}: eligible boards can supply at most {cap} of {r.n} pieces")
    visits = 0

    def tick():
        nonlocal visits
        visits += 1
        if visits > limit:
            raise SearchLimit(f"search budget {limit} reached; feasibility undecided")

    @lru_cache(maxsize=16000)
    def search(layer, remaining):
        tick()
        if layer == len(order):
            return ()
        ring = order[layer]
        caps = [(i, bisect_right(costs[ring], remaining[i])-1) for i in eligible[ring]]
        caps = sorted(((i, cap) for i, cap in caps if cap), key=lambda p: (remaining[p[0]], p[0]))
        suffix = [0]*(len(caps)+1)
        for j in reversed(range(len(caps))):
            suffix[j] = suffix[j+1] + caps[j][1]

        def choices(j, needed, selected):
            tick()
            if needed == 0:
                yield tuple(selected)
            elif needed <= suffix[j]:
                i, cap = caps[j]
                minimum = max(0, needed - suffix[j+1])
                for n in range(min(needed, cap), minimum-1, -1):
                    if n:
                        selected.append((i, n))
                    yield from choices(j+1, needed-n, selected)
                    if n:
                        selected.pop()

        for batch in choices(0, ring.n, []):
            sizes = list(remaining)
            for i, count in batch:
                sizes[i] -= costs[ring][count]
            rest = search(layer+1, tuple(sizes))
            if rest is not None:
                return ((ring, batch),) + rest
        return None

    result = search(0, tuple(b.capacity for b in boards))
    if result is None:
        raise InventoryError("no feasible assignment after enumerating eligible batch counts")
    return dict(result), visits
