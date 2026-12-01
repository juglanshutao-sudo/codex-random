"""Exact finite-volume remapping and sharp mass-defect certificates in one dimension."""
import argparse
from bisect import bisect_right
from decimal import Decimal
from fractions import Fraction as Q
import json
from pathlib import Path
import sys


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal, Q)):
        raise ValueError("use integers, decimal JSON numbers, or rational strings")
    try:
        return Q(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError(f"invalid finite rational: {value!r}") from exc


def vector(values):
    if not isinstance(values, (tuple, list)):
        raise ValueError("expected a JSON array")
    return tuple(map(rational, values))


def grid(edges):
    edges = vector(edges)
    if len(edges) < 2 or any(a >= b for a, b in zip(edges, edges[1:])):
        raise ValueError("edges must contain at least two strictly increasing coordinates")
    return edges


def widths(edges):
    return tuple(b - a for a, b in zip(edges, edges[1:]))


def operator(source, target, method):
    """Rows of (source index, positive weight), on identical domains."""
    source, target = grid(source), grid(target)
    if (source[0], source[-1]) != (target[0], target[-1]):
        raise ValueError("source and target must span the same interval")
    rows = []
    if method == "overlap":
        first = 0
        for a, b in zip(target, target[1:]):
            while source[first + 1] <= a:
                first += 1
            i, row = first, []
            while source[i] < b:
                length = min(b, source[i + 1]) - max(a, source[i])
                row.append((i, length / (b - a)))
                i += 1
            rows.append(tuple(row))
        return tuple(rows)
    if method != "centers":
        raise ValueError(f"unknown transfer method: {method}")
    mids = tuple((a + b) / 2 for a, b in zip(source, source[1:]))
    for a, b in zip(target, target[1:]):
        x = (a + b) / 2
        if x <= mids[0]:
            rows.append(((0, Q(1)),))
        elif x >= mids[-1]:
            rows.append(((len(mids) - 1, Q(1)),))
        else:
            i = bisect_right(mids, x) - 1
            f = (x - mids[i]) / (mids[i + 1] - mids[i])
            rows.append(((i, 1 - f), (i + 1, f)) if f else ((i, Q(1)),))
    return tuple(rows)


def transfer(rows, values):
    return tuple(sum(w * values[i] for i, w in row) for row in rows)


def integral(spacings, values):
    return sum((h * u for h, u in zip(spacings, values, strict=True)), Q(0))


def variance(spacings, values):
    length = sum(spacings)
    mean = integral(spacings, values) / length
    return integral(spacings, ((u - mean) ** 2 for u in values)) / length


def audit(source, target, values, method):
    rows = operator(source, target, method)
    hs, ht = widths(source), widths(target)
    defect = [-h for h in hs]
    for h, row in zip(ht, rows):
        for i, w in row:
            defect[i] += h * w
    witness = tuple(int(d > 0) for d in defect)
    target_values = transfer(rows, values)
    return {
        "weights": rows,
        "target_averages": target_values,
        "target_mass": integral(ht, target_values),
        "signed_mass_error": integral(ht, target_values) - integral(hs, values),
        "target_variance": variance(ht, target_values),
        "defect": tuple(defect),
        "unit_box_max_abs_error": sum(abs(d) for d in defect) / 2,
        "witness": witness,
        "witness_signed_mass_error": integral(ht, transfer(rows, witness)) - integral(hs, witness),
    }


def box_extrema(defect, bounds):
    low = tuple(a if d >= 0 else b for d, (a, b) in zip(defect, bounds, strict=True))
    high = tuple(b if d >= 0 else a for d, (a, b) in zip(defect, bounds, strict=True))
    return {"minimum": integral(defect, low), "maximum": integral(defect, high),
            "argmin": low, "argmax": high}


def analyze(source, target, values, bounds=None):
    source, target, values = grid(source), grid(target), vector(values)
    if len(values) != len(source) - 1:
        raise ValueError("provide exactly one average per source cell")
    methods = {m: audit(source, target, values, m) for m in ("overlap", "centers")}
    if bounds is not None:
        if not isinstance(bounds, (tuple, list)) or len(bounds) != len(values):
            raise ValueError("provide one [low, high] pair per source cell")
        box = [vector(pair) for pair in bounds]
        if any(len(pair) != 2 or not pair[0] <= value <= pair[1]
               for pair, value in zip(box, values)):
            raise ValueError("each interval must contain its source average")
        for entry in methods.values():
            entry["box_extrema"] = box_extrema(entry["defect"], box)
    return {
        "source_edges": source, "target_edges": target, "source_averages": values,
        "source_mass": integral(widths(source), values), "source_variance": variance(widths(source), values),
        "methods": methods
    }


def load_case(path):
    data = json.loads(Path(path).read_text(encoding="utf8"), parse_float=Decimal)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    keys = ("source_edges", "target_edges", "source_averages")
    if not set(keys) <= set(data) or set(data) - {*keys, "bounds"}:
        raise ValueError("expected fields: " + ", ".join(keys))
    required = tuple(vector(data[key]) for key in keys)
    return (*required, data["bounds"]) if "bounds" in data else required


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="JSON with source_edges, target_edges and source_averages")
    args = parser.parse_args()
    try:
        report = analyze(*load_case(args.case))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"volume-ledger: {exc}\n")
    json.dump(report, sys.stdout, indent=2, default=str)
    print()


if __name__ == "__main__":
    main()
