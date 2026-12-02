"""Integer coordinates and lossless needle-order encoding for a bead rope."""
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re


DRAFT = "bead-rung/draft-1"
ORDER = "bead-rung/order-1"
MAX_ROUNDS = 240


class PatternError(ValueError):
    pass


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise PatternError(f"duplicate field or palette symbol: {key}")
        data[key] = value
    return data


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def json_text(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def integer(value, label, low, high):
    if type(value) is not int or not low <= value <= high:
        raise PatternError(f"{label} must be an integer from {low} through {high}")
    return value


def label(value, field):
    if not isinstance(value, str) or not value.strip() or not re.fullmatch(r"[ -~]{1,64}", value):
        raise PatternError(f"{field} needs 1 to 64 printable ASCII characters")
    return value


def spec(data, version):
    if not isinstance(data, dict) or data.get("format") != version:
        raise PatternError(f"expected format {version}")
    title = label(data.get("title"), "title")
    around = integer(data.get("around"), "around", 3, 24)
    start = integer(data.get("start_column"), "start_column", 1, around)
    copies = integer(data.get("copies"), "copies", 1, MAX_ROUNDS)
    travel = data.get("travel")
    if travel not in ("east", "west"):
        raise PatternError("travel must be east or west")
    palette = data.get("palette")
    if not isinstance(palette, dict) or not 1 <= len(palette) <= 26:
        raise PatternError("palette needs 1 to 26 symbols")
    for code, color in palette.items():
        if not re.fullmatch(r"[A-Z]", code) or not isinstance(color, dict):
            raise PatternError("each palette entry needs a single uppercase letter and a color object")
        label(color.get("name"), f"{code} name")
        if not isinstance(color.get("hex"), str) or not re.fullmatch(r"#[A-Fa-f0-9]{6}", color["hex"]):
            raise PatternError(f"{code} requires a six-digit #RRGGBB value")
    return dict(title=title, around=around, start_column=start, travel=travel, copies=copies, palette=palette)


def start_cell(meta, r):
    step = 1 if meta["travel"] == "east" else -1
    return ((2 * (meta["start_column"] - 1) - step * r) // 2) % meta["around"]


def positions(meta, rounds):
    step = 1 if meta["travel"] == "east" else -1
    for r in range(rounds):
        start = start_cell(meta, r)
        for k in range(meta["around"]):
            yield r, (start + step * k) % meta["around"]


def pack(codes):
    return [[code, sum(1 for _ in run)] for code, run in groupby(codes)]


def compile_pattern(draft):
    meta = spec(draft, DRAFT)
    rows = draft.get("rows")
    if not isinstance(rows, list) or not 1 <= len(rows) * meta["copies"] <= MAX_ROUNDS:
        raise PatternError(f"rows must expand to 1 through {MAX_ROUNDS} rounds")
    for index, row in enumerate(rows, 1):
        if not isinstance(row, str) or len(row) != meta["around"]:
            raise PatternError(f"round {index} needs {meta['around']} symbols")
        unknown = set(row) - meta["palette"].keys()
        if unknown:
            raise PatternError(f"round {index} has unknown symbols: {sorted(unknown)}")
    worked = [rows[r % len(rows)][c] for r, c in positions(meta, len(rows) * meta["copies"])]
    return {"format": ORDER, **meta, "motif_rounds": len(rows), "load_runs": pack(reversed(worked))}


def decode(order):
    meta = spec(order, ORDER)
    height = integer(order.get("motif_rounds"), "motif_rounds", 1, MAX_ROUNDS)
    rounds = height * meta["copies"]
    if rounds > MAX_ROUNDS:
        raise PatternError(f"order exceeds {MAX_ROUNDS} rounds")
    total = rounds * meta["around"]
    runs = order.get("load_runs")
    if not isinstance(runs, list) or not runs:
        raise PatternError("load_runs must contain [symbol, count] pairs")
    needle = []
    for i, pair in enumerate(runs, 1):
        if not isinstance(pair, list) or len(pair) != 2 or not isinstance(pair[0], str) or pair[0] not in meta["palette"]:
            raise PatternError(f"invalid load run {i}")
        count = integer(pair[1], f"run {i} count", 1, total)
        if len(needle) + count > total:
            raise PatternError(f"run {i} exceeds expected strand length {total}")
        needle.extend([pair[0]] * count)
    if len(needle) != total:
        raise PatternError(f"expected {total} needle beads, found {len(needle)}")
    rows = [[""] * meta["around"] for _ in range(rounds)]
    for (r, c), code in zip(positions(meta, rounds), reversed(needle), strict=True):
        rows[r][c] = code
    rows = ["".join(row) for row in rows]
    return meta, rows, "".join(needle)


def unwind(order):
    meta, rows, _ = decode(order)
    height = order["motif_rounds"]
    if rows[:height] * meta["copies"] == rows:
        rows = rows[:height]
    else:
        meta["copies"] = 1
    return {"format": DRAFT, **meta, "rows": rows}


def inventory(needle):
    return Counter(needle)
