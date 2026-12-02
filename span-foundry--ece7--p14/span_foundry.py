"""Integer rectangle region algebra. Public entry point: evaluate(document)."""
import argparse
from collections import defaultdict
from heapq import merge
from itertools import chain, groupby
import json
import operator
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

_OPERATIONS = {"union": operator.or_, "intersection": operator.and_,
               "difference": lambda a, b: a and not b, "xor": operator.xor}


class RegionError(ValueError):
    """The document does not describe a supported region."""


def _array(value, where, size=None):
    if not isinstance(value, (tuple, list)) or (size is not None and len(value) != size):
        expected = "an array" if size is None else f"an array of length {size}"
        raise RegionError(f"{where}: expected {expected}")
    return value


def _integer(value, where):
    if type(value) is not int:
        raise RegionError(f"{where}: expected an integer")
    return value


def _add_band(bands, y0, y1, runs):
    if not runs or y1 <= y0:
        return
    if bands and bands[-1][1] == y0 and bands[-1][2] == runs:
        y0 = bands.pop()[0]
    bands.append((y0, y1, runs))


def _record(changes, x0, y0, x1, y1):
    if x0 < x1 and y0 < y1:
        changes[y0].append((x0, x1, 1))
        changes[y1].append((x0, x1, -1))


def _from_rectangles(rectangles, where):
    changes = defaultdict(list)
    for i, rect in enumerate(_array(rectangles, where)):
        at = f"{where}[{i}]"
        x0, y0, x1, y1 = (_integer(v, at) for v in _array(rect, at, 4))
        if x0 > x1 or y0 > y1:
            raise RegionError(f"{at}: reversed endpoints")
        _record(changes, x0, y0, x1, y1)
    return _sweep(changes)


def _from_raw_bands(value, where):
    changes = defaultdict(list)
    for i, band in enumerate(_array(value, where)):
        at = f"{where}[{i}]"
        y0, y1, spans = _array(band, at, 3)
        _integer(y0, at + "[0]")
        _integer(y1, at + "[1]")
        if y0 > y1:
            raise RegionError(f"{at}: reversed band endpoints")
        for j, pair in enumerate(_array(spans, at + "[2]")):
            pos = f"{at}[2][{j}]"
            lo, hi = (_integer(x, pos) for x in _array(pair, pos, 2))
            if lo > hi:
                raise RegionError(f"{pos}: reversed span endpoints")
            _record(changes, lo, y0, hi, y1)
    return _sweep(changes)


def _flat_sweep(changes, levels):
    bands = []
    deltas = {}
    for y, next_y in zip(levels, levels[1:]):
        for x0, x1, step in changes[y]:
            for x, delta in ((x0, step), (x1, -step)):
                deltas[x] = deltas.get(x, 0) + delta
                if not deltas[x]:
                    del deltas[x]
        count = 0
        start = None
        runs = []
        for x in sorted(deltas):
            if count == 0:
                start = x
            count += deltas[x]
            if count == 0:
                runs.append((start, x))
        _add_band(bands, y, next_y, tuple(runs))
    return bands


class _Coverage:
    """Covered elementary x intervals, with multiplicity for coincident rectangles."""

    def __init__(self, changes):
        self.axis = sorted({x for events in changes.values() for lo, hi, _ in events for x in (lo, hi)})
        self.index = {x: i for i, x in enumerate(self.axis)}
        self.size = len(self.axis) - 1
        self.count = [0] * (4 * self.size)
        self.filled = [0] * (4 * self.size)

    def update(self, x0, x1, step):
        self._update(1, 0, self.size, self.index[x0], self.index[x1], step)

    def _update(self, node, lo, hi, start, stop, step):
        if start <= lo and hi <= stop:
            self.count[node] += step
        else:
            mid = (lo + hi) // 2
            if start < mid:
                self._update(2 * node, lo, mid, start, stop, step)
            if mid < stop:
                self._update(2 * node + 1, mid, hi, start, stop, step)
        if self.count[node]:
            self.filled[node] = hi - lo
        elif hi == lo + 1:
            self.filled[node] = 0
        else:
            self.filled[node] = self.filled[2 * node] + self.filled[2 * node + 1]

    def runs(self):
        runs = []
        self._collect(1, 0, self.size, runs)
        return tuple(runs)

    def _collect(self, node, lo, hi, runs):
        filled = self.filled[node]
        if not filled:
            return
        if filled == hi - lo:
            start = self.axis[lo]
            if runs and runs[-1][1] == start:
                start = runs.pop()[0]
            runs.append((start, self.axis[hi]))
            return
        mid = (lo + hi) // 2
        self._collect(2 * node, lo, mid, runs)
        self._collect(2 * node + 1, mid, hi, runs)


def _sweep(changes):
    levels = sorted(changes)
    # Few simultaneous rectangles make a short endpoint map cheaper than an index.
    if len(levels) >= 16:
        active = 0
        for y in levels:
            active += sum(event[2] for event in changes[y])
            if active > 24:
                return _tree_sweep(changes, levels)
    return _flat_sweep(changes, levels)


def _tree_sweep(changes, levels):
    cover = _Coverage(changes)
    result = []
    runs = ()
    for y, next_y in zip(levels, levels[1:]):
        changed = False
        for x0, x1, step in changes[y]:
            previous = cover.filled[1]
            cover.update(x0, x1, step)
            # One insertion/deletion is monotone. Equal counts imply identical coverage
            # for that event; compare each event, since a group may exchange equal widths.
            if cover.filled[1] != previous:
                changed = True
        if changed:
            runs = cover.runs()
        _add_band(result, y, next_y, runs)
    return result


def _runs_op(a, b, name):
    operation = _OPERATIONS[name]
    if not a or not b or a == b:
        if a == b:
            return a if operation(True, True) else ()
        return a if a and operation(True, False) else b if b and operation(False, True) else ()
    # Both endpoint streams are sorted. Toggle both memberships before deciding at a shared x.
    events = merge(((x, 0) for x in chain.from_iterable(a)),
                   ((x, 1) for x in chain.from_iterable(b)))
    inside = [False, False]
    selected = False
    start = None
    runs = []
    for x, events_at_x in groupby(events, key=operator.itemgetter(0)):
        for _, index in events_at_x:
            inside[index] = not inside[index]
        take = operation(*inside)
        if take != selected:
            if take:
                start = x
            else:
                runs.append((start, x))
            selected = take
    return tuple(runs)


def _events(bands, index):
    for y0, y1, runs in bands:
        yield y0, index, runs
        yield y1, index, ()


def _combine(a, b, name):
    active = [(), ()]
    bands = []
    previous_y = None
    # Stable per-input order handles the end and start of consecutive bands at one y.
    events = merge(_events(a, 0), _events(b, 1), key=operator.itemgetter(0))
    for y, events_at_y in groupby(events, key=operator.itemgetter(0)):
        if previous_y is not None:
            _add_band(bands, previous_y, y, _runs_op(*active, name))
        for _, index, runs in events_at_y:
            active[index] = runs
        previous_y = y
    return bands


def _width(runs):
    return sum(x1 - x0 for x0, x1 in runs)


def _overlap_width(a, b):
    """Length shared by two nonempty ordered span lists, without building a new list."""
    total = i = j = 0
    while i < len(a) and j < len(b):
        lo_a, hi_a = a[i]
        lo_b, hi_b = b[j]
        lo, hi = max(lo_a, lo_b), min(hi_a, hi_b)
        if lo < hi:
            total += hi - lo
        if hi_a <= hi_b:
            i += 1
        if hi_b <= hi_a:
            j += 1
    return total


def _measure(bands):
    area = perimeter = 0
    previous_y, previous_runs = None, ()
    for y0, y1, runs in bands:
        width, height = _width(runs), y1 - y0
        area += width * height
        perimeter += 2 * (width + height * len(runs))
        if previous_y == y0:
            # Each shared horizontal edge occurred once in each incident band.
            perimeter -= 2 * _overlap_width(previous_runs, runs)
        previous_y, previous_runs = y1, runs
    return area, perimeter


def _read_bands(value, where):
    bands = []
    for i, band in enumerate(_array(value, where)):
        at = f"{where}[{i}]"
        y0, y1, raw = _array(band, at, 3)
        _integer(y0, at)
        _integer(y1, at)
        if y0 >= y1 or (bands and bands[-1][1] > y0):
            raise RegionError(f"{at}: bands must be positive, ordered and disjoint")
        runs = []
        for j, pair in enumerate(_array(raw, at)):
            pos = f"{at}[2][{j}]"
            lo, hi = (_integer(v, pos) for v in _array(pair, pos, 2))
            if lo >= hi or (runs and runs[-1][1] >= lo):
                raise RegionError(f"{pos}: spans must be positive, ordered and separated")
            runs.append((lo, hi))
        runs = tuple(runs)
        if not runs or (bands and bands[-1][1] == y0 and bands[-1][2] == runs):
            raise RegionError(f"{at}: empty or vertically mergeable band")
        bands.append((y0, y1, runs))
    return bands


def _evaluate(node, where, depth):
    if depth > 128:
        raise RegionError(f"{where}: expression exceeds 128 levels")
    if not isinstance(node, dict):
        raise RegionError(f"{where}: expected an object")
    keys = set(node)
    if keys == {"rects"}:
        return _from_rectangles(node["rects"], where + ".rects")
    if keys == {"raw_bands"}:
        return _from_raw_bands(node["raw_bands"], where + ".raw_bands")
    if keys == {"bands"} or keys == {"bands", "area", "perimeter"}:
        bands = _read_bands(node["bands"], where + ".bands")
        if "area" in node:
            measures = tuple(_integer(node[k], where + "." + k) for k in ("area", "perimeter"))
            if measures != _measure(bands):
                raise RegionError(f"{where}: stored area or perimeter disagrees with bands")
        return bands
    if keys == {"op", "args"}:
        name = node["op"]
        if not isinstance(name, str) or name not in _OPERATIONS:
            raise RegionError(f"{where}.op: expected union, intersection, difference or xor")
        args = _array(node["args"], where + ".args", 2)
        a, b = (_evaluate(arg, f"{where}.args[{i}]", depth + 1) for i, arg in enumerate(args))
        return _combine(a, b, name)
    raise RegionError(f"{where}: expected rects, raw_bands, bands, a saved result, or op with args")


def evaluate(document):
    """Evaluate a finite JSON-shaped region. Return fresh canonical bands, area and perimeter."""
    bands = _evaluate(document, "$", 0)
    area, perimeter = _measure(bands)
    return {"bands": [[y0, y1, [list(pair) for pair in runs]] for y0, y1, runs in bands],
            "area": area, "perimeter": perimeter}


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise RegionError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _save(path, result):
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(result)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate integer rectangle regions as canonical horizontal bands.")
    parser.add_argument("input", nargs="?", default="-", help="JSON expression (default: stdin)")
    parser.add_argument("-o", "--output", help="write JSON atomically to this file (default: stdout)")
    args = parser.parse_args(argv)
    try:
        source = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        document = json.loads(source, object_pairs_hook=_unique_object)
        result = json.dumps(evaluate(document), separators=(",", ":")) + "\n"
        if args.output:
            _save(Path(args.output), result)
        else:
            sys.stdout.write(result)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"span-foundry: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
