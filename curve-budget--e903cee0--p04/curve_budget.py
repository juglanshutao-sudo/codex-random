"""Fixed-count line-chart decimation. Run with --help for the CSV interface."""
import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path


METHODS = ("uniform", "extrema", "lttb")


def _unit_axis(values):
    lo, hi = min(values), max(values)
    span = hi - lo
    if not math.isfinite(span):
        raise ValueError("axis span exceeds finite floating-point range")
    if not span:
        return [0.5] * len(values), 0.0
    return [(v - lo) / span for v in values], span


def _pixel_line(a, b):
    """Inclusive Bresenham segment on an integer lattice."""
    x, y = a
    tx, ty = b
    dx, dy = abs(tx - x), -abs(ty - y)
    sx, sy = 1 if x < tx else -1, 1 if y < ty else -1
    err = dx + dy
    while True:
        yield x, y
        if (x, y) == (tx, ty):
            break
        doubled = 2 * err
        if doubled >= dy:
            err += dy
            x += sx
        if doubled <= dx:
            err += dx
            y += sy


class Series:
    def __init__(self, x, y):
        self.x, self.y = list(map(float, x)), list(map(float, y))
        self.n = len(self.x)
        if self.n < 2 or len(self.y) != self.n:
            raise ValueError("expected matching x and y columns with at least two points")
        if not all(map(math.isfinite, self.x)) or not all(map(math.isfinite, self.y)):
            raise ValueError("coordinates must be finite")
        self.u, _ = _unit_axis(self.x)
        if any(b <= a for a, b in zip(self.u, self.u[1:])):
            raise ValueError("timestamps must be strictly increasing at working precision")
        self.v, self.y_span = _unit_axis(self.y)

    def select(self, method, budget):
        if method not in METHODS:
            raise ValueError(f"unknown method {method!r}")
        if type(budget) is not int or not 2 <= budget <= self.n:
            raise ValueError(f"budget must be an integer in [2, {self.n}]")
        if budget == self.n:
            return list(range(self.n))
        if budget == 2:
            return [0, self.n - 1]
        if method == "uniform":
            steps = budget - 1
            return [(2*j*(self.n - 1) + steps) // (2*steps) for j in range(budget)]
        slots = budget - 2
        # Each logical slot receives at least one input. Pair adjacent slots
        # for extrema and leave the trailing single slot for odd budgets.
        edges = [1 + j*(self.n - 2)//slots for j in range(slots + 1)]
        if method == "extrema":
            return self._extrema(edges)
        return self._lttb(edges)

    def _extrema(self, edges):
        chosen = [0]
        for j in range(0, len(edges) - 1, 2):
            start = edges[j]
            if j + 2 < len(edges):
                bucket = range(start, edges[j + 2])
                low = min(bucket, key=self.y.__getitem__)
                high = max(reversed(bucket), key=self.y.__getitem__)
                chosen.extend(sorted((low, high)))
            else:
                stop = edges[-1]
                # The remaining vertex targets the greatest deviation from
                # the chord between the two observations bordering its slot.
                chosen.append(max(range(start, stop), key=lambda i: abs(
                    self.v[i] - self._estimate(start - 1, stop, i))))
        return chosen + [self.n - 1]

    def _lttb(self, edges):
        chosen = [0]
        for j, (start, stop) in enumerate(zip(edges, edges[1:])):
            next_stop = edges[j + 2] if j + 2 < len(edges) else self.n
            cx = math.fsum(self.u[stop:next_stop]) / (next_stop - stop)
            cy = math.fsum(self.v[stop:next_stop]) / (next_stop - stop)
            ax, ay = self.u[chosen[-1]], self.v[chosen[-1]]
            def twice_area(i):
                return abs((cx - ax)*(self.v[i] - ay) - (cy - ay)*(self.u[i] - ax))
            chosen.append(max(range(start, stop), key=twice_area))
        return chosen + [self.n - 1]

    def _estimate(self, a, b, i):
        fraction = (self.u[i] - self.u[a]) / (self.u[b] - self.u[a])
        return self.v[a] + fraction*(self.v[b] - self.v[a])

    def _pixels(self, indices, width, height):
        def coordinate(i):
            return (math.floor(self.u[i]*(width - 1) + 0.5),
                    math.floor(self.v[i]*(height - 1) + 0.5))
        occupied = set()
        for a, b in zip(indices, indices[1:]):
            occupied.update(_pixel_line(coordinate(a), coordinate(b)))
        return occupied

    def scores(self, indices, width=96, height=40):
        if width < 2 or height < 2:
            raise ValueError("camera width and height must each be at least two")
        if (not indices or indices[0] != 0 or indices[-1] != self.n - 1 or
                any(b <= a for a, b in zip(indices, indices[1:]))):
            raise ValueError("indices must span the series and strictly increase")
        residuals = []
        for a, b in zip(indices, indices[1:]):
            span = self.x[b] - self.x[a]
            for i in range(a + 1, b):
                # Work with local signal differences. A distant outlier must
                # not erase an otherwise exactly representable residual.
                left = (self.x[b] - self.x[i]) / span
                right = (self.x[i] - self.x[a]) / span
                term_a = left * (self.y[i] - self.y[a])
                term_b = right * (self.y[i] - self.y[b])
                residual = math.fsum((term_a, term_b))
                # If both terms cancel to within their rounding error, retain
                # the exact binary64 coordinates for the determinant.
                magnitude = max(abs(term_a), abs(term_b))
                if magnitude and abs(residual) <= 8 * math.ulp(magnitude):
                    xa, xi, xb = map(Fraction, (self.x[a], self.x[i], self.x[b]))
                    ya, yi, yb = map(Fraction, (self.y[a], self.y[i], self.y[b]))
                    residual = float(((xb-xi)*(yi-ya) + (xi-xa)*(yi-yb)) / (xb-xa))
                residuals.append(residual)
        scale = max(map(abs, residuals), default=0.0)
        rmse = 0.0
        if scale:
            scaled_sum = math.fsum((r / scale) ** 2 for r in residuals)
            rmse = scale * math.sqrt(scaled_sum / self.n)
        ref = self._pixels(range(self.n), width, height)
        reduced = self._pixels(indices, width, height)
        return {"rmse": rmse,
                "pixel_loss": len(ref ^ reduced) / len(ref | reduced)}


def read_series(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ["x","y"]:
            raise ValueError("expected CSV header x,y")
        x, y = [], []
        for row in reader:
            if len(row) != 2:
                raise ValueError(f"line {reader.line_num}: expected two columns")
            try:
                xi, yi = map(float, row)
            except ValueError:
                raise ValueError(f"line {reader.line_num}: invalid numeric coordinate") from None
            x.append(xi)
            y.append(yi)
    return Series(x, y)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="UTF-8 CSV with x,y header in temporal order")
    parser.add_argument("--method", choices=METHODS, default="lttb")
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--width", type=int, default=96, help="comparison raster width")
    parser.add_argument("--height", type=int, default=40, help="comparison raster height")
    args = parser.parse_args()
    try:
        series = read_series(args.csv)
        indices = series.select(args.method, args.budget)
        scores = series.scores(indices, args.width, args.height)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps({"method": args.method, "budget": args.budget, "input_count": series.n,
                      "camera": [args.width, args.height], "indices": indices,
                      "vertices": [[series.x[i], series.y[i]] for i in indices], **scores},
                     allow_nan=False))


if __name__ == "__main__":
    main()
