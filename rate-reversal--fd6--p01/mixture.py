"""Exact sign sensitivity between two independently normalized standard populations."""
import csv
from dataclasses import replace
from fractions import Fraction

from rates import audit, certificate


def target_mixture(rows, stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["stratum", "weight"]:
        raise ValueError("the second standard needs the header stratum,weight")
    weights = {}
    for record in reader:
        if None in record or None in record.values():
            raise ValueError(f"line {reader.line_num}: expected a stratum and a weight")
        name = record["stratum"].strip()
        try:
            weight = Fraction(record["weight"])
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"line {reader.line_num}: invalid weight") from exc
        if name in weights or weight < 0:
            raise ValueError(f"line {reader.line_num}: repeated stratum or negative weight")
        weights[name] = weight
    if set(weights) != {row.stratum for row in rows} or not any(weights.values()):
        raise ValueError("standards must name the same strata and have positive total weight")

    first = audit(rows)["standardized"]
    second = audit([replace(row, weight=weights[row.stratum]) for row in rows])["standardized"]
    # The assignment achieving each bound is independent of any nonnegative
    # target shares. Consequently mixing normalized standards mixes the bounds.
    breaks = {Fraction(0), Fraction(1)}
    for bound in ("lower", "upper"):
        change = second[bound] - first[bound]
        if change:
            root = -first[bound] / change
            if 0 < root < 1:
                breaks.add(root)
    points = sorted(breaks)

    def evaluate(t):
        low = (1-t)*first["lower"] + t*second["lower"]
        high = (1-t)*first["upper"] + t*second["upper"]
        return {"t": t, "lower": low, "upper": high, "sign": certificate(low, high)}

    segments = []
    for left, right in zip(points, points[1:]):
        segments.append({"left": left, "right": right, "sign": evaluate((left+right)/2)["sign"]})
    return {"parameter": "t is the second standard's mixing share, after each standard is normalized",
            "breakpoints": points, "at_breakpoints": [evaluate(t) for t in points],
            "open_segments": segments}
