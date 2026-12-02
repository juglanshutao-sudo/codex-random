"""Find a witness for a bounded stock of whole sheets. All lengths integer mm."""
from functools import lru_cache
from itertools import product

EXACT_PIECES = 12


def waste(w, h):
    return {"kind": "offcut", "size": [w, h]}


def cut(w, h, axis, at, a, b):
    return {"kind": "cut", "size": [w, h], "axis": axis, "at": at, "a": a, "b": b}


def fitting(w, h, pw, ph, k):
    # A trim may consume an entire kerf flush with the stock edge.
    return all(d == 0 or d >= max(k, 1) for d in (w - pw, h - ph))


def isolate(w, h, part, pw, ph, turned, k, vertical_first):
    result = {"kind": "part", "size": [pw, ph], "id": part.id, "rotated": turned}
    current_w, current_h = pw, ph
    # Build the inner trim first; the first physical cut becomes the root.
    for axis in ("HV" if vertical_first else "VH"):
        if axis == "H" and current_h < h:
            result = cut(current_w, h, axis, ph, result, waste(current_w, h - ph - k))
            current_h = h
        if axis == "V" and current_w < w:
            result = cut(w, current_h, axis, pw, result, waste(w - pw - k, current_h))
            current_w = w
    return result


def greedy(job):
    """Best fitting free rectangle; prefer open sheets and a short total kerf."""
    trees = [waste(s.w, s.h) for s in job.sheets]
    slots = list(enumerate(trees))
    opened = set()
    pieces = [p for p in job.parts for _ in range(p.qty)]
    for part in sorted(pieces, key=lambda p: (-p.w * p.h, -max(p.w, p.h), p.id)):
        best = None
        for j, (sheet, node) in enumerate(slots):
            w, h = node["size"]
            for pw, ph, turned in part.orientations():
                if not fitting(w, h, pw, ph, job.kerf):
                    continue
                for vertical_first in (True, False):
                    if vertical_first:
                        length = (h if w > pw else 0) + (pw if h > ph else 0)
                    else:
                        length = (w if h > ph else 0) + (ph if w > pw else 0)
                    score = (sheet not in opened, w*h, length, sheet, j, turned, not vertical_first)
                    if best is None or score < best[0]:
                        best = (score, j, pw, ph, turned, vertical_first)
        if best is None:
            return None
        _, j, pw, ph, turned, vertical_first = best
        sheet, node = slots.pop(j)
        opened.add(sheet)
        node.update(isolate(*node["size"], part, pw, ph, turned, job.kerf, vertical_first))
        branch = node
        while branch["kind"] == "cut":
            offcut = branch["b"]
            if min(offcut["size"]) > 0:
                slots.append((sheet, offcut))
            branch = branch["a"]
    return trees


class BudgetExhausted(Exception):
    pass


class Meter:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    def tick(self):
        if self.used >= self.limit:
            raise BudgetExhausted
        self.used += 1


def exact(job, meter):
    parts, sheets, k = job.parts, job.sheets, job.kerf
    demand = tuple(p.qty for p in parts)
    remaining_area = [0] * (len(sheets) + 1)
    for i in reversed(range(len(sheets))):
        remaining_area[i] = remaining_area[i+1] + sheets[i].w*sheets[i].h

    @lru_cache(maxsize=8192)
    def area(counts):
        return sum(n*p.w*p.h for n, p in zip(counts, parts))

    def groups(counts, symmetric):
        first = next(i for i, n in enumerate(counts) if n)
        ranges = [range(n, -1, -1) for n in counts]
        if symmetric:
            # Mirror an occupied split if necessary to put one copy of 'first' in A.
            ranges[first] = range(counts[first], 0, -1)
        for left in product(*ranges):
            meter.tick()
            if symmetric and left == counts:
                continue
            yield left, tuple(n-a for n, a in zip(counts, left))

    @lru_cache(maxsize=12000)
    def plate(w, h, counts):
        meter.tick()
        if area(counts) > w*h:
            return None
        present = [p for p, n in zip(parts, counts) if n]
        if not present:
            return waste(w, h)
        if any(not any(pw <= w and ph <= h for pw, ph, _ in p.orientations())
               for p in present):
            return None
        if sum(counts) == 1:
            for pw, ph, turned in present[0].orientations():
                if fitting(w, h, pw, ph, k):
                    return isolate(w, h, present[0], pw, ph, turned, k, True)
            return None

        for left, right in groups(counts, symmetric=True):
            for axis, length, span in (("V", w, h), ("H", h, w)):
                # Each side must have enough area for its own pieces.
                low = (area(left) + span - 1) // span
                high = length - k - (area(right) + span - 1) // span
                for at in range(low, high + 1):
                    meter.tick()
                    far = length - k - at
                    if axis == "V":
                        dims_a, dims_b = (at, h), (far, h)
                    else:
                        dims_a, dims_b = (w, at), (w, far)
                    a = plate(*dims_a, left)
                    if a is None:
                        continue
                    b = plate(*dims_b, right)
                    if b is not None:
                        return cut(w, h, axis, at, a, b)
        return None

    @lru_cache(maxsize=4096)
    def assign(i, counts):
        meter.tick()
        if not any(counts):
            return tuple(waste(s.w, s.h) for s in sheets[i:])
        if area(counts) > remaining_area[i]:
            return None
        s = sheets[i]
        for take, rest in groups(counts, symmetric=False):
            if area(rest) > remaining_area[i+1]:
                continue
            root = plate(s.w, s.h, take)
            if root is None:
                continue
            tail = assign(i+1, rest)
            if tail is not None:
                return (root,) + tail
        return None

    try:
        return assign(0, demand)
    finally:
        # These memo tables close over the order and one another.
        for cache in (assign, plate, area):
            cache.cache_clear()


def plan(job, strategy, budget):
    base = {"schema": "kerf-tree/1", "order_sha256": job.digest}
    meter = Meter(budget)

    def finish(status, reason, trees=None):
        out = dict(base, status=status, reason=reason, exact_work=meter.used)
        if trees is not None:
            out["trees"] = list(trees)
        return out

    if sum(p.w*p.h*p.qty for p in job.parts) > sum(s.w*s.h for s in job.sheets):
        return finish("infeasible", "demand_area_exceeds_stock")
    for p in job.parts:
        if not any(w <= s.w and h <= s.h for w, h, _ in p.orientations() for s in job.sheets):
            return finish("infeasible", "orientation_will_not_fit")
    if strategy == "auto":
        roots = greedy(job)
        if roots is not None:
            return finish("feasible", "greedy_witness", roots)
    if sum(p.qty for p in job.parts) > EXACT_PIECES:
        return finish("unknown", "exact_piece_limit")
    try:
        roots = exact(job, meter)
    except BudgetExhausted:
        return finish("unknown", "exact_work_limit")
    if roots is None:
        return finish("infeasible", "exact_space_exhausted")
    return finish("feasible", "exact_witness", roots)
