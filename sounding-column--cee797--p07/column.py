"""Offline pressure-integrated water vapour ledger for IGRA 2.x soundings."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

G = 9.80665
SENTINEL = {-8888: "removed_by_IGRA_QA", -9999: "missing"}


def soundings(stream):
    """Retain at most one launch. Line numbers always refer to the input file."""
    header, rows = None, []
    for number, line in enumerate(stream, 1):
        line = line.rstrip("\r\n")
        if line.startswith("#"):
            if header:
                yield finish_block(header, rows)
            try:
                count = int(line[32:36])
                if count < 0 or len(line) < 36:
                    raise ValueError
                station = line[1:12]
                utc = f"{line[13:17]}-{line[18:20]}-{line[21:23]}T{line[24:26]}"
            except ValueError:
                raise ValueError(f"line {number}: malformed IGRA header") from None
            header = dict(station=station, utc=utc, header_line=number, raw_header=line,
                          release_hhmm=line[27:31], declared_levels=count)
            rows = []
        elif header:
            rows.append((number, line))
            if len(rows) > header["declared_levels"]:
                raise ValueError(f"line {number}: more records than NUMLEV")
        else:
            raise ValueError(f"line {number}: expected an IGRA sounding header")
    if header:
        yield finish_block(header, rows)


def finish_block(header, rows):
    if len(rows) != header["declared_levels"]:
        raise ValueError(f"header line {header['header_line']}: NUMLEV "
                         f"{header['declared_levels']} but found {len(rows)}")
    return header, rows


def parse_level(number, raw):
    record = dict(line=number, raw=raw, p_hpa=None, ratio=None, issues=[])
    if len(raw) < 39:
        # Prevent a truncated final field from becoming a plausible humidity.
        record["issues"].append("truncated_record")
    for key, start, end in [("pressure", 9, 15), ("temperature", 22, 27), ("depression", 34, 39)]:
        try:
            if len(raw) < end:
                raise ValueError
            value = int(raw[start:end])
        except ValueError:
            record["issues"].append(key + "_unreadable")
            continue
        if value in SENTINEL:
            record["issues"].append(key + "_" + SENTINEL[value])
        elif key == "pressure":
            if 0 < value <= 110000:
                record["p_hpa"] = value / 100
            else:
                record["issues"].append("pressure_outside_0_to_1100_hPa")
        elif key == "temperature":
            record["temperature_c"] = value / 10
            if not -150 <= value / 10 <= 65:
                record["issues"].append("temperature_outside_method_domain")
        else:
            record["depression_c"] = value / 10
            if value < 0:
                record["issues"].append("negative_depression")
    if record["issues"]:
        return record
    td = record["temperature_c"] - record["depression_c"]
    record["dewpoint_c"] = td
    if td < -150:
        record["issues"].append("dewpoint_outside_method_domain")
        return record
    e = 6.112 * math.exp(17.67 * td / (243.5 + td))
    record["vapour_hpa"] = e
    if e >= record["p_hpa"]:
        record["issues"].append("vapour_pressure_at_or_above_total")
    else:
        record["ratio"] = 0.622 * e / (record["p_hpa"] - e)
    return record


def knots_from(rows):
    records = [parse_level(i, raw) for i, raw in rows]
    groups = defaultdict(list)
    for record in records:
        if record["p_hpa"] is not None:
            groups[record["p_hpa"]].append(record)
    knots = []
    for p, group in sorted(groups.items(), reverse=True):
        good = [rec for rec in group if rec["ratio"] is not None]
        ratios = {rec["ratio"] for rec in good}
        r = None
        if len(ratios) == 1:
            r = good[0]["ratio"]
            for rec in good[1:]:
                rec["issues"].append("duplicate_identical_ratio")
        elif len(ratios) > 1:
            for rec in good:
                rec["issues"].append("conflicting_duplicate")
        knots.append(dict(p=p, r=r, rows=[rec["line"] for rec in group],
                          used_line=good[0]["line"] if r is not None else None))
    return records, knots


def partition(knots, bottom, top, max_gap):
    for value in (bottom, top, max_gap):
        if not math.isfinite(value):
            raise ValueError("bounds and maximum spacing must be finite")
    if not 0 < top < bottom <= 1100 or max_gap <= 0:
        raise ValueError("require 0 < top < bottom <= 1100 hPa and positive max-gap")
    slabs = []

    def gap(lo, hi, reason, lines):
        if lo > hi:
            slabs.append(dict(bottom_hpa=lo, top_hpa=hi, kind="gap", reason=reason,
                              source_lines=lines, pw_mm=None))

    if not knots:
        gap(bottom, top, "no_positioned_levels", [])
        return slabs
    gap(bottom, max(knots[0]["p"], top), "below_profile", knots[0]["rows"])
    for a, b in zip(knots, knots[1:]):
        pa, pb = a["p"], b["p"]
        lo, hi = min(bottom, pa), max(top, pb)
        if lo <= hi:
            continue
        if a["r"] is None or b["r"] is None:
            gap(lo, hi, "unusable_endpoint", a["rows"] + b["rows"])
            continue
        if pa - pb > max_gap + 1e-10:
            gap(lo, hi, "spacing_exceeds_limit", [a["used_line"], b["used_line"]])
            continue

        def edge(p):
            fraction = (pa - p) / (pa - pb)
            if p == pa or p == pb:
                k = a if p == pa else b
                return dict(hpa=p, ratio=k["r"], origin="observed",
                            line=k["used_line"])
            return dict(hpa=p, ratio=(1 - fraction)*a["r"] + fraction*b["r"],
                        origin="linear_in_pressure", weight_at_upper=fraction)

        start, end = edge(lo), edge(hi)
        value = (start["ratio"] + end["ratio"]) * (lo - hi) * 50 / G
        slabs.append(dict(bottom_hpa=lo, top_hpa=hi, kind="integrated",
                          source_lines=[a["used_line"], b["used_line"]],
                          bracket_hpa=[pa, pb], bottom_edge=start, top_edge=end, pw_mm=value))
    gap(min(bottom, knots[-1]["p"]), top, "above_profile", knots[-1]["rows"])
    return slabs


def report(header, rows, bottom, top, max_gap):
    records, knots = knots_from(rows)
    slabs = partition(knots, bottom, top, max_gap)
    good = [s for s in slabs if s["kind"] == "integrated"]
    complete = len(good) == len(slabs)
    covered = math.fsum(s["bottom_hpa"] - s["top_hpa"] for s in good)
    total = math.fsum(s["pw_mm"] for s in good)
    return dict(launch=header, status="complete" if complete else "partial" if good else "uncovered",
                bottom_hpa=bottom, top_hpa=top, covered_hpa=covered,
                coverage_fraction=covered/(bottom-top), supported_pw_mm=total if good else None,
                column_pw_mm=total if complete else None, max_gap_hpa=max_gap,
                method="Liquid Bolton e(Td), r=0.622e/(p-e), linear r(p), trapezoids / 9.80665",
                intervals=slabs, records=records)


def render(result):
    launch = result["launch"]
    print(f"{launch['station']}  {launch['utc']} UTC  |  {result['status'].upper()}")
    print(f"{result['bottom_hpa']:g}–{result['top_hpa']:g} hPa   "
          f"coverage {result['covered_hpa']:.2f} hPa ({result['coverage_fraction']:.1%})")
    val = result['supported_pw_mm']
    print("Integrated on supported intervals (mm):", "n/a" if val is None else f"{val:.4f}")
    print("Complete column (mm):", "n/a" if result["column_pw_mm"] is None else f"{val:.4f}")
    print(f"{result['method']}  |  maximum spacing {result['max_gap_hpa']:g} hPa")
    print("bottom hPa   top hPa    contribution mm   lines   boundary origins / gap reason")
    for slab in result["intervals"]:
        reason = slab.get("reason")
        value = "—" if reason else f"{slab['pw_mm']:.5f}"
        origins = reason or (slab["bottom_edge"]["origin"] + " / " + slab["top_edge"]["origin"])
        print(f"{slab['bottom_hpa']:10.2f}{slab['top_hpa']:10.2f}{value:>19}   "
              f"{','.join(map(str, slab['source_lines'])):<8} {origins}")
    issues = [r for r in result["records"] if r["issues"]]
    if issues:
        print("Source record issues (entire launch):")
        for rec in issues:
            print(f"  line {rec['line']}: {', '.join(rec['issues'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    listings = cmd.add_parser("list", help="list nominal UTC hours and header lines")
    listings.add_argument("file", type=Path)
    run = cmd.add_parser("integrate", help="audit one launch and selected pressure column")
    run.add_argument("file", type=Path)
    for key in ("station", "utc"):
        run.add_argument("--" + key, required=True)
    for key in ("bottom", "top"):
        run.add_argument("--" + key, type=float, required=True, metavar="HPA")
    run.add_argument("--max-gap", type=float, default=100, metavar="HPA")
    run.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    match = None
    try:
        with args.file.open(encoding="ascii") as stream:
            for header, rows in soundings(stream):
                if args.command == "list":
                    print(header["station"], header["utc"], header["declared_levels"], header["header_line"])
                elif header["station"] == args.station and header["utc"] == args.utc:
                    if match:
                        raise ValueError("ambiguous station/hour in input")
                    match = header, rows
        if args.command == "integrate":
            if match is None:
                raise ValueError("station/hour not found; use list to inspect nominal UTC")
            result = report(*match, args.bottom, args.top, args.max_gap)
            if args.format == "json":
                print(json.dumps(result, indent=2, allow_nan=False))
            else:
                render(result)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
