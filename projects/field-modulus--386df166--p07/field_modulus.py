#!/usr/bin/env python3
"""Audit one IAGA-2002 geomagnetic record stream."""
import argparse
import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import shutil
from contextlib import nullcontext

FIELDS = ("line", "block", "station", "date", "time", "reported", "x_nt", "y_nt", "z_nt",
          "vector_nt", "reported_f_nt", "reported_g_nt", "difference_nt",
          "method", "quality", "indicators")
HEADERS = ("Format", "IAGA CODE", "Reported", "Data Type")
LAYOUTS = {"XYZF", "XYZG", "DHZF", "DHZG", "HDZF", "HDZG"}
FILL = {r"99999(?:[.]9*0*)?": "missing", r"88888(?:[.]8*0*)?": "unobserved"}


def value(token):
    if not re.fullmatch(r"[-+]?[0-9]{1,6}(?:[.][0-9]{1,3})?", token):
        raise ValueError(f"invalid field value {token!r}")
    for pattern, reason in FILL.items():
        if re.fullmatch(pattern, token.removeprefix("+")):
            return None, reason
    return Decimal(token), None


def read_tolerance(token):
    try:
        t = Decimal(token)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("expected a decimal threshold") from None
    if not t.is_finite() or t < 0:
        raise argparse.ArgumentTypeError("tolerance must be finite and nonnegative")
    return t


def exceeds_limit(raw, tolerance):
    # Physical readings have at most six integer and three fraction digits.
    # Even the largest possible discrepancy falls below 3 million nT.
    if tolerance >= 3_000_000:
        return False
    if "G" in raw:
        return abs(raw["G"]) > tolerance
    # In milli-nT units, S and f² are integers. Any nonzero difference
    # |sqrt(S)-f| = |S-f²|/(sqrt(S)+f) exceeds 1e-13 nT on this input range.
    t = Fraction(0) if tolerance < Decimal("1e-13") else Fraction(tolerance) * 1000
    axes = "HZ" if "H" in raw else "XYZ"
    squared = sum(int(raw[c] * 1000) ** 2 for c in axes)
    scalar = int(raw["F"] * 1000)
    lo, hi = scalar - t, scalar + t
    return squared > hi * hi or (lo > 0 and squared < lo * lo)


def schema(headers, columns):
    for key in HEADERS:
        if not headers.get(key):
            raise ValueError(f"missing {key} header")
    if headers["Format"] != "IAGA-2002":
        raise ValueError("expected IAGA-2002")
    code, layout = headers["IAGA CODE"], headers["Reported"]
    if not re.fullmatch(r"[A-Z]{3}", code):
        raise ValueError("invalid IAGA CODE")
    if layout not in LAYOUTS:
        raise ValueError(f"unsupported Reported layout {layout!r}")
    if columns != ["DATE", "TIME", "DOY"] + [code + c for c in layout]:
        raise ValueError("column labels disagree with IAGA CODE or Reported")
    if headers["Data Type"].lower() not in {"definitive", "provisional", "quasi-definitive", "quasi definitive"}:
        raise ValueError("closure requires absolute field data, check Data Type")
    return code, layout


def validate_time(day, clock, doy):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError(f"invalid date {day}")
    calendar_day = date.fromisoformat(day)
    if doy != f"{calendar_day.timetuple().tm_yday:03}":
        raise ValueError("DOY disagrees with DATE")
    if not re.fullmatch(r"(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:[.][0-9]{3})?|24:00:00(?:[.]000)?)", clock):
        raise ValueError(f"invalid time {clock}")


def audit(tokens, code, layout, line, block, provenance, tolerance):
    if len(tokens) != 7:
        raise ValueError("expected date, time, day of year and four components")
    day, clock, doy, *numbers = tokens
    validate_time(day, clock, doy)
    raw, notes = {}, []
    for key, token in zip(layout, numbers):
        reading, reason = value(token)
        raw[key] = reading
        if reason:
            notes.append(f"{key}={reason}")
    if any(raw.get(k) is not None and raw[k] < 0 for k in ("H", "F")):
        raise ValueError("negative field magnitude H or F")
    x, y, z = raw.get("X"), raw.get("Y"), raw["Z"]
    h = raw.get("H")
    if x is not None and y is not None:
        h = math.hypot(x, y)
    if "D" in raw and h is not None and raw["D"] is not None:
        theta = math.radians(raw["D"] / 60)
        x, y = float(h) * math.cos(theta), float(h) * math.sin(theta)
    magnitude = math.hypot(h, z) if h is not None and z is not None else None
    diff = None
    quality = "unavailable"
    if "G" in raw:
        method = "reported_g"
        if magnitude is not None:
            diff = raw["G"]
    else:
        method = "f_" + provenance
        if magnitude is not None and raw["F"] is not None:
            diff = magnitude - float(raw["F"])
    if diff is not None:
        if method in {"f_unknown", "f_calculated"}:
            quality = "provenance_unknown" if method == "f_unknown" else "dependent"
        else:
            quality = "exceeds" if exceeds_limit(raw, tolerance) else "within"
    return dict(zip(FIELDS, (line, block, code, day, clock, layout, x, y, z, magnitude,
                             raw.get("F"), raw.get("G"), diff, method, quality, "|".join(notes))))


def rows(lines, provenance, tolerance):
    headers = {}
    active = None
    block_no = 0
    count = 0
    for n, line in enumerate(lines, 1):
        line = line.strip().removesuffix("|").strip()
        if not line or line.startswith("#"):
            continue
        try:
            if active and re.match(r"Format(?:\s|$)", line, re.I):
                if not count:
                    raise ValueError("previous data block is empty")
                headers, active, count = {}, None, 0
            tokens = line.split()
            if tokens[0] == "DATE":
                if active:
                    raise ValueError("unexpected second data header without Format")
                active = schema(headers, tokens)
                block_no += 1
            elif active:
                yield audit(tokens, *active, n, block_no, provenance, tolerance)
                count += 1
            else:
                if re.match(r"[0-9]", line):
                    raise ValueError("data before column header")
                for key in HEADERS:
                    if re.match(re.escape(key) + r"\s+", line, re.I):
                        if key in headers:
                            raise ValueError(f"duplicate {key} header")
                        headers[key] = line[len(key):].strip()
                        break
        except ValueError as exc:
            raise ValueError(f"line {n}: {exc}") from exc
    if not active or not count:
        raise ValueError("missing data header or empty data block")


def write_report(stream, provenance, tolerance, destination):
    # Stage output so a bad row in a later block cannot publish a partial CSV.
    quality = Counter()
    blocks = []
    with tempfile.SpooledTemporaryFile(max_size=1 << 20, mode="w+", newline="",
                                       encoding="utf-8") as spool:
        writer = csv.DictWriter(spool, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows(stream, provenance, tolerance):
            if row["block"] > len(blocks):
                blocks.append({"block": row["block"], "station": row["station"],
                               "reported": row["reported"], "rows": 0, "quality": Counter(),
                               "peak_assessed": None})
            item = blocks[-1]
            item["rows"] += 1
            status = row["quality"]
            item["quality"][status] += 1
            quality[status] += 1
            if status in {"within", "exceeds"}:
                delta = float(row["difference_nt"])
                peak = item["peak_assessed"]
                if peak is None or abs(delta) > abs(peak["difference_nt"]):
                    item["peak_assessed"] = {"line": row["line"], "difference_nt": delta,
                                             "date": row["date"], "time": row["time"]}
            writer.writerow({k: f"{v:.6f}" if isinstance(v, (float, Decimal)) else v
                             for k, v in row.items()})
        spool.seek(0)
        shutil.copyfileobj(spool, destination)
    return {"rows": sum(quality.values()), "tolerance_nt": str(tolerance),
            "quality": quality, "blocks": blocks}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="IAGA-2002 text path or - for stdin")
    p.add_argument("--f-source", choices=("unknown", "independent", "calculated"), default="unknown",
                   help="origin of reported F, as verified from station metadata")
    p.add_argument("--tolerance", type=read_tolerance, default=Decimal("1"), metavar="NT",
                   help="absolute diagnostic threshold in nT (default 1)")
    args = p.parse_args(argv)
    try:
        source = (nullcontext(sys.stdin) if args.file == "-" else
                  Path(args.file).open(encoding="utf-8-sig"))
        with source as stream:
            summary = write_report(stream, args.f_source, args.tolerance, sys.stdout)
        print(json.dumps(summary, sort_keys=True), file=sys.stderr)
    except (ValueError, OSError) as exc:
        print(f"field-modulus: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
