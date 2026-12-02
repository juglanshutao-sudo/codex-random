"""Millimetre geometry and direction-constrained, ordered-layer routing."""
from dataclasses import dataclass
from math import dist, isfinite
import re


@dataclass(frozen=True)
class Stroke:
    id: str
    layer: int
    points: tuple
    locked: bool

    def directions(self):
        return (False,) if self.locked or self.points[0] == self.points[-1] else (False, True)

    def start(self, reverse):
        return self.points[-1 if reverse else 0]

    def end(self, reverse):
        return self.points[0 if reverse else -1]


@dataclass(frozen=True)
class Layer:
    id: str
    color: str
    width: float
    indices: tuple


@dataclass(frozen=True)
class Job:
    title: str
    page: tuple
    start: tuple
    finish: tuple | None
    layers: tuple
    strokes: tuple


def fields(item, required, optional, location):
    if not isinstance(item, dict):
        raise ValueError(f"{location}: expected an object")
    missing = set(required.split()) - item.keys()
    extra = item.keys() - set((required + " " + optional).split())
    if missing or extra:
        raise ValueError(f"{location}: missing={sorted(missing)}, unknown={sorted(extra)}")


def number(v, location, limit):
    if type(v) not in (int, float) or not 0 <= v <= limit or not isfinite(v):
        raise ValueError(f"{location}: expected a finite number between 0 and {limit}")
    return float(v)


def point(v, location, bounds):
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        raise ValueError(f"{location}: expected [x, y]")
    return tuple(number(value, location, bound) for value, bound in zip(v, bounds))


def identifier(value, seen, where):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value):
        raise ValueError(f"{where}: expected a 1–64 character ASCII identifier starting with a letter")
    if value in seen:
        raise ValueError(f"{where}: duplicate id {value}")
    seen.add(value)
    return value


def read_job(doc):
    fields(doc, "format title page_mm start_mm layers", "finish_mm", "job")
    if doc["format"] != "plot-route/1":
        raise ValueError("format: expected plot-route/1")
    title = doc["title"]
    if not isinstance(title, str) or not 1 <= len(title) <= 160 or not title.isprintable():
        raise ValueError("title: expected 1–160 printable characters")
    page = point(doc["page_mm"], "page_mm", (10000, 10000))
    if min(page) <= 0:
        raise ValueError("page_mm: dimensions must be positive")
    start = point(doc["start_mm"], "start_mm", page)
    finish = None if doc.get("finish_mm") is None else point(doc["finish_mm"], "finish_mm", page)
    if not isinstance(doc["layers"], list) or not doc["layers"]:
        raise ValueError("layers: expected a nonempty ordered array")
    layers, strokes = [], []
    layer_ids, stroke_ids = set(), set()
    count = 0
    for layer_no, raw in enumerate(doc["layers"]):
        fields(raw, "id color width_mm strokes", "", f"layer {layer_no}")
        name = identifier(raw["id"], layer_ids, "layer id")
        if not isinstance(raw["color"], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", raw["color"]):
            raise ValueError(f"{name}: expected color #rrggbb")
        width = number(raw["width_mm"], "width_mm", 100)
        if width <= 0:
            raise ValueError(f"{name}: width_mm must be positive")
        if not isinstance(raw["strokes"], list) or not raw["strokes"]:
            raise ValueError(f"{name}: expected at least one stroke")
        if len(raw["strokes"]) + len(strokes) > 2000:
            raise ValueError("job exceeds 2000 strokes")
        first = len(strokes)
        for item in raw["strokes"]:
            fields(item, "id points locked", "", name)
            sid = identifier(item["id"], stroke_ids, "stroke id")
            if type(item["locked"]) is not bool:
                raise ValueError(f"{sid}: locked must be true or false")
            if not isinstance(item["points"], list) or len(item["points"]) < 2:
                raise ValueError(f"{sid}: need at least two samples")
            count += len(item["points"])
            if count > 500000:
                raise ValueError("job exceeds 500000 sampled points")
            samples = tuple(point(p, sid, page) for p in item["points"])
            strokes.append(Stroke(sid, layer_no, samples, item["locked"]))
        layers.append(Layer(name, raw["color"], width, tuple(range(first, len(strokes)))))
    return Job(title, page, start, finish, tuple(layers), tuple(strokes))


def measure(job, route):
    at = job.start
    total = 0.0
    for i, rev in route:
        stroke = job.strokes[i]
        total += dist(at, stroke.start(rev))
        at = stroke.end(rev)
    return total + (dist(at, job.finish) if job.finish is not None else 0.0)


def exact(job):
    """Frontier survives pen changes. A node links to its winning predecessor."""
    frontier = [(0.0, job.start, None)]
    for layer in job.layers:
        ids = layer.indices
        full = (1 << len(ids)) - 1
        states = [{} for _ in range(full + 1)]
        for j, i in enumerate(ids):
            s = job.strokes[i]
            for rev in s.directions():
                cost, endpoint, previous = min(frontier, key=lambda f: f[0] + dist(f[1], s.start(rev)))
                # The chosen endpoint is needed in this first inter-layer transition.
                start_cost = cost + dist(endpoint, s.start(rev))
                states[1 << j][i, rev] = (start_cost, ((i, rev), previous))
        for mask in range(1, full):
            for (i, rev), (cost, node) in states[mask].items():
                at = job.strokes[i].end(rev)
                pending = full ^ mask
                while pending:
                    bit = pending & -pending
                    pending -= bit
                    nxt = ids[bit.bit_length() - 1]
                    s = job.strokes[nxt]
                    target = states[mask | bit]
                    for flip in s.directions():
                        key = (nxt, flip)
                        new_cost = cost + dist(at, s.start(flip))
                        if key not in target or new_cost < target[key][0]:
                            target[key] = (new_cost, (key, node))
            states[mask].clear()
        frontier = [(cost, job.strokes[i].end(rev), node)
                    for (i, rev), (cost, node) in states[full].items()]
    _, _, node = min(frontier, key=lambda f: f[0] + (dist(f[1], job.finish) if job.finish else 0))
    result = []
    while node is not None:
        move, node = node
        result.append(move)
    return result[::-1]


def orient_order(job, order):
    """For a given order, solve all allowed directions exactly in linear time."""
    previous = [(0.0, job.start)]
    predecessors = []
    for i in order:
        s = job.strokes[i]
        current, links = [], []
        for rev in s.directions():
            candidates = [cost + dist(at, s.start(rev)) for cost, at in previous]
            best = min(range(len(candidates)), key=candidates.__getitem__)
            current.append((candidates[best], s.end(rev)))
            links.append(best)
        predecessors.append(links)
        previous = current
    totals = [cost + (dist(at, job.finish) if job.finish else 0) for cost, at in previous]
    state = min(range(len(totals)), key=totals.__getitem__)
    cost = totals[state]
    backwards = []
    for i, links in zip(reversed(order), reversed(predecessors)):
        backwards.append((i, bool(state)))
        state = links[state]
    return cost, backwards[::-1]


def nearest_order(job):
    at, order = job.start, []
    for layer in job.layers:
        remaining = set(layer.indices)
        while remaining:
            _, i, rev = min((dist(at, job.strokes[k].start(r)), k, r)
                            for k in remaining for r in job.strokes[k].directions())
            order.append(i)
            at = job.strokes[i].end(rev)
            remaining.remove(i)
    return order


def seed_route(job):
    native = list(range(len(job.strokes)))
    proposals = [orient_order(job, order) for order in (native, nearest_order(job))]
    return min(proposals, key=lambda p: p[0])[1]


def quick(job):
    """Improve a legal seed by bounded within-layer relocations, then reorient."""
    route = seed_route(job)
    n = len(route)
    for _ in range(8 if n <= 250 else 4):
        starts = [job.strokes[i].start(r) for i, r in route]
        ends = [job.strokes[i].end(r) for i, r in route]
        # Index k is the old predecessor of the reinserted stroke; k=-1 is home.
        following = starts + [job.finish]
        previous = [job.start] + ends
        best_gain, move = 1e-10, None
        for layer in job.layers:
            first, last = layer.indices[0], layer.indices[-1]
            for i in range(first, last + 1):
                old = job.strokes[route[i][0]]
                left, right = previous[i], following[i + 1]
                remove_gain = dist(left, starts[i])
                if right is not None:
                    remove_gain += dist(ends[i], right) - dist(left, right)
                for k in range(max(first - 1, i - 14), min(last, i + 14) + 1):
                    if k in (i - 1, i):
                        continue
                    before, after = previous[k + 1], following[k + 1]
                    freed = remove_gain + (dist(before, after) if after is not None else 0)
                    for rev in old.directions():
                        gain = freed - dist(before, old.start(rev))
                        if after is not None:
                            gain -= dist(old.end(rev), after)
                        if gain > best_gain:
                            best_gain, move = gain, (i, k)
        if move is None:
            break
        i, k = move
        order = [idx for idx, rev in route]
        idx = order.pop(i)
        order.insert(k if i < k else k + 1, idx)
        candidate_cost, candidate = orient_order(job, order)
        if candidate_cost >= measure(job, route):
            break
        route = candidate
    return route


def solve(job, mode="auto"):
    sizes = [len(layer.indices) for layer in job.layers]
    allowed = max(sizes) <= 12 and sum(n * n * (1 << n) for n in sizes) <= 2000000
    if mode == "exact" and not allowed:
        raise ValueError("exact state budget exceeded; use --mode auto or quick")
    if mode == "exact" or (mode == "auto" and allowed):
        return exact(job), "exact"
    return quick(job), "quick"
