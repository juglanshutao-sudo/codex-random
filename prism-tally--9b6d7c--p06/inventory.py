"""Variable-radius inventory in feet, inches and acres. Standard library only."""
import csv
import hashlib
import io
import math
import re
from fractions import Fraction

POINT_FIELDS = ("point", "baf_ft2_ac")
TREE_FIELDS = ("point", "tree", "species", "dbh_in", "basis", "distance_ft", "slope_pct")
TIE = {"half": 0.5, "in": 1.0, "out": 0.0}
NUMBER = re.compile(r"[+-]?(?:[0-9]{1,12}(?:\.[0-9]{0,12})?|\.[0-9]{1,12})\Z")


class InputError(ValueError):
    pass


def read_rows(path, fields):
    raw = path.read_bytes()
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, None)
        if not header or sorted(header) != sorted(fields):
            raise InputError(f"{path.name}: header must contain exactly {','.join(fields)}")
        rows = []
        for values in reader:
            if not values:
                continue
            if len(values) != len(header):
                raise InputError(f"{path.name}:{reader.line_num}: wrong field count")
            rows.append((reader.line_num, dict(zip(header, (v.strip() for v in values)))))
    except (UnicodeError, csv.Error) as exc:
        raise InputError(f"{path.name}: invalid UTF-8 CSV ({exc})") from exc
    return rows, {"file": path.name, "sha256": hashlib.sha256(raw).hexdigest()}


def number(text, field):
    if not NUMBER.fullmatch(text):
        raise InputError(f"{field}: expected a plain decimal (max 12 digits each side)")
    return Fraction(text)


def positive(text, field):
    n = number(text, field)
    if n <= 0:
        raise InputError(f"{field}: must be greater than zero")
    return n


def label(text, field):
    if not text or any(not c.isprintable() for c in text):
        raise InputError(f"{field}: provide a nonempty printable label")
    return text


def distance_squared(row):
    basis = row["basis"]
    if basis in ("prism-in", "prism-out"):
        if row["distance_ft"] or row["slope_pct"]:
            raise InputError("prism sighting: leave distance_ft and slope_pct blank")
        return None
    if basis not in ("horizontal", "slope"):
        raise InputError("basis: expected horizontal, slope, prism-in or prism-out")
    distance = number(row["distance_ft"], "distance_ft")
    if distance < 0:
        raise InputError("distance_ft: must be nonnegative")
    if basis == "slope":
        grade = number(row["slope_pct"], "slope_pct") / 100
        return distance ** 2 / (1 + grade ** 2)
    if row["slope_pct"]:
        raise InputError("horizontal: leave slope_pct blank")
    return distance ** 2


def limit_squared(dbh, baf):
    return dbh ** 2 * 43560 / (576 * baf)


def measure(row, baf, boundary):
    dbh = positive(row["dbh_in"], "dbh_in")
    radius_sq = limit_squared(dbh, baf)
    radius = math.sqrt(radius_sq)
    horizontal = margin = None
    horizontal_sq = distance_squared(row)
    if horizontal_sq is None:
        status = row["basis"].removeprefix("prism-")
    else:
        delta_sq = radius_sq - horizontal_sq
        status = "in" if delta_sq > 0 else "out" if delta_sq < 0 else "boundary"
        horizontal = math.sqrt(horizontal_sq)
        # Avoid cancellation when the difference lies below display precision.
        margin = float(delta_sq) / (radius + horizontal)
    weight = TIE[boundary] if status == "boundary" else float(status == "in")
    stem_area = math.pi * (float(dbh) / 24) ** 2
    expansion = float(baf) / stem_area
    return {**row, "baf_ft2_ac": float(baf), "horizontal_ft": horizontal,
            "limit_ft": radius, "margin_ft": margin, "decision": status,
            "weight": weight, "stem_area_ft2": stem_area,
            "full_expansion_tpa": expansion, "point_ba_ft2_ac": weight * float(baf),
            "point_tpa": weight * expansion}


def totals(trees, divisor=1):
    return {"ba_ft2_ac": math.fsum(t["point_ba_ft2_ac"] for t in trees) / divisor,
            "tpa": math.fsum(t["point_tpa"] for t in trees) / divisor}


def estimate(point_path, tree_path, boundary):
    points, point_source = read_rows(point_path, POINT_FIELDS)
    trees, tree_source = read_rows(tree_path, TREE_FIELDS)
    sources = {"points": point_source, "trees": tree_source}
    return estimate_rows(points, trees, sources, boundary)


def estimate_rows(points, trees, sources, boundary, version="prism-tally/2"):
    if boundary not in TIE:
        raise InputError(f"unknown boundary policy {boundary!r}")
    factors = {}
    for line, row in points:
        try:
            key = label(row["point"], "point")
            if key in factors:
                raise InputError(f"duplicate point {key!r}")
            factors[key] = positive(row["baf_ft2_ac"], "baf_ft2_ac")
        except InputError as exc:
            raise InputError(f"{sources['points']['file']}:{line}: {exc}") from exc
    if not factors:
        raise InputError(f"{sources['points']['file']}: list at least one completed sample point")
    n = len(factors)
    all_trees = []
    by_point = {key: [] for key in factors}
    by_species = {}
    keys = set()
    for line, row in trees:
        try:
            point = row["point"]
            if point not in factors:
                raise InputError(f"unregistered point {point!r}")
            tree = label(row["tree"], "tree")
            species = label(row["species"], "species")
            if (point, tree) in keys:
                raise InputError(f"duplicate tree {point!r}/{tree!r}")
            keys.add((point, tree))
            measured = measure(row, factors[point], boundary)
        except InputError as exc:
            raise InputError(f"{sources['trees']['file']}:{line}: {exc}") from exc
        measured.update(source_line=line, stand_ba_ft2_ac=measured["point_ba_ft2_ac"] / n,
                        stand_tpa=measured["point_tpa"] / n)
        all_trees.append(measured)
        by_point[point].append(measured)
        by_species.setdefault(species, []).append(measured)
    point_table = [{"point": key, "baf_ft2_ac": float(factors[key]), "records": len(group),
                    "weighted_tally": sum(t["weight"] for t in group), **totals(group)}
                   for key, group in by_point.items()]
    if version == "prism-tally/2":
        for result, (_, row) in zip(point_table, points):
            result["baf_input"] = row["baf_ft2_ac"]
    return {
        "format": version, "boundary_policy": boundary,
        "sources": sources,
        "stand": {"points": n, "records": len(all_trees),
                  "no_records_points": sum(p["records"] == 0 for p in point_table),
                  "zero_tally_points": sum(p["weighted_tally"] == 0 for p in point_table),
                  "boundary_records": sum(t["decision"] == "boundary" for t in all_trees),
                  **totals(all_trees, n)},
        "points": point_table,
        "species": [{"species": s, **totals(group, n)} for s, group in sorted(by_species.items())],
        "trees": all_trees,
    }
