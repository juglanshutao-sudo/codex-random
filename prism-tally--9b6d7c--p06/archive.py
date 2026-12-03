"""Recalculate archived field cards before displaying their estimates."""
import json
import math
import re
from decimal import Decimal

from inventory import InputError, TREE_FIELDS, estimate_rows


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def compare(saved, expected, field):
    if isinstance(expected, dict):
        if not isinstance(saved, dict):
            raise InputError(f"{field}: expected an object")
        for key, value in expected.items():
            if key not in saved:
                raise InputError(f"{field}.{key}: missing")
            compare(saved[key], value, f"{field}.{key}")
    elif isinstance(expected, list):
        if not isinstance(saved, list) or len(saved) != len(expected):
            raise InputError(f"{field}: expected {len(expected)} entries")
        for i, value in enumerate(expected):
            compare(saved[i], value, f"{field}[{i}]")
    else:
        if isinstance(expected, float):
            # A few ulps allow for libm differences across machines.
            same = (type(saved) in (float, int) and math.isfinite(saved)
                    and math.isclose(saved, expected, rel_tol=2e-15, abs_tol=0))
        else:
            same = type(saved) is type(expected) and saved == expected
        if not same:
            raise InputError(f"{field}: stored {saved!r}, calculated {expected!r}")


def reopen(path):
    archived = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(archived, dict) or archived.get("format") not in ("prism-tally/1", "prism-tally/2"):
        raise InputError("expected a prism-tally/1 or prism-tally/2 report")
    version = archived["format"]
    try:
        sources = archived["sources"]
        for kind in ("points", "trees"):
            source = sources[kind]
            if not isinstance(source["file"], str) or not re.fullmatch("[0-9a-f]{64}", source["sha256"]):
                raise InputError(f"sources.{kind}: invalid source metadata")
        points = []
        for i, p in enumerate(archived["points"]):
            if version == "prism-tally/1":
                # V1 stored the point-level BAF only as a JSON number.
                raw = format(Decimal(str(p["baf_ft2_ac"])), "f")
            else:
                raw = p["baf_input"]
            if not isinstance(raw, str) or not isinstance(p["point"], str):
                raise InputError(f"points[{i}]: expected text point and BAF inputs")
            points.append((i + 2, {"point": p["point"], "baf_ft2_ac": raw}))
        trees = []
        previous_line = 1
        for i, t in enumerate(archived["trees"]):
            row = {field: t[field] for field in TREE_FIELDS}
            line = t["source_line"]
            if not all(isinstance(v, str) for v in row.values()):
                raise InputError(f"trees[{i}]: raw measurements must be text")
            if type(line) is not int or line <= previous_line:
                raise InputError(f"trees[{i}].source_line: expected increasing CSV line number")
            trees.append((line, row))
            previous_line = line
        expected = estimate_rows(points, trees, sources, archived["boundary_policy"], version)
        compare(archived, expected, "report")
    except (KeyError, TypeError, OverflowError, ArithmeticError) as exc:
        raise InputError(f"invalid report structure or numeric field: {exc}") from exc
    return expected
