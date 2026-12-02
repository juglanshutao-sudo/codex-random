#!/usr/bin/env python3
"""Audit one IAGA-2002 geomagnetic record stream."""
import argparse
import csv
from collections import Counter
from datetime import date
import json
import math
from pathlib import Path
import re
import sys

FIELDS = ("line", "station", "date", "time", "reported", "x_nt", "y_nt", "z_nt",
          "vector_nt", "reported_f_nt", "reported_g_nt", "difference_nt",
          "method", "quality", "indicators")
HEADERS = ("Format", "IAGA CODE", "Reported", "Data Type")
LAYOUTS = {"XYZF", "XYZG", "DHZF", "DHZG", "HDZF", "HDZG"}
FILL = {r"99999(?:[.]9*0*)?": "missing", r"88888(?:[.]8*0*)?": "unobserved"}


def value(token):
    for pattern, reason in FILL.items():
        if re.fullmatch(pattern, token):
            return None, reason
    if not re.fullmatch(r"[-+]?[0-9]{1,6}(?:[.][0-9]{1,3})?", token):
        raise ValueError(f"invalid field value {token!r}")
    return float(token), None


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


def audit(tokens, code, layout, line, provenance, tolerance):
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
        x, y = h * math.cos(theta), h * math.sin(theta)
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
            diff = magnitude - raw["F"]
    if diff is not None:
        if method in {"f_unknown", "f_calculated"}:
            quality = "provenance_unknown" if method == "f_unknown" else "dependent"
        else:
            quality = "exceeds" if abs(diff) > tolerance else "within"
    return dict(zip(FIELDS, (line, code, day, clock, layout, x, y, z, magnitude,
                             raw.get("F"), raw.get("G"), diff, method, quality, "|".join(notes))))


def rows(lines, provenance, tolerance):
    headers = {}
    active = None
    count = 0
    for n, line in enumerate(lines, 1):
        line = line.strip().removesuffix("|").strip()
        if not line or line.startswith("#"):
            continue
        try:
            if line.startswith("DATE "):
                if active:
                    raise ValueError("unexpected second data header")
                active = schema(headers, line.split())
            elif active:
                yield audit(line.split(), *active, n, provenance, tolerance)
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


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="IAGA-2002 text path or - for stdin")
    p.add_argument("--f-source", choices=("unknown", "independent", "calculated"), default="unknown",
                   help="origin of reported F, as verified from station metadata")
    p.add_argument("--tolerance", type=float, default=1.0, metavar="NT",
                   help="absolute diagnostic threshold in nT (default 1)")
    args = p.parse_args(argv)
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        p.error("tolerance must be finite and nonnegative")
    try:
        if args.file == "-":
            output = list(rows(sys.stdin, args.f_source, args.tolerance))
        else:
            with Path(args.file).open(encoding="utf-8-sig") as stream:
                output = list(rows(stream, args.f_source, args.tolerance))
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in output:
            writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()})
        print(json.dumps({"rows": len(output), "tolerance_nt": args.tolerance,
                          "quality": Counter(r["quality"] for r in output)}, sort_keys=True), file=sys.stderr)
    except (ValueError, OSError) as exc:
        print(f"field-modulus: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
