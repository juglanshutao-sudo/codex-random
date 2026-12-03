"""Offline pressure-integrated water vapour ledger for IGRA 2.x soundings."""
import argparse
from collections import defaultdict
from datetime import date
from itertools import groupby
import json
import math
from pathlib import Path
import re
import sys

G = 9.80665
SENTINEL = {-8888: "removed_by_IGRA_QA", -9999: "missing"}


def fixed_integer(field, width, *, signed=False):
    """Accept ASCII digits and leading field padding, with an optional minus."""
    pattern = r" *-?[0-9]+" if signed else r" *[0-9]+"
    if len(field) != width or not re.fullmatch(pattern, field):
        raise ValueError(f"invalid {width}-column integer {field!r}")
    return int(field)


def decode_header(number, line):
    try:
        if len(line) < 36 or any(line[i] != " " for i in (12, 17, 20, 23, 26, 31)):
            raise ValueError("invalid header field boundaries")
        year = fixed_integer(line[13:17], 4)
        month = fixed_integer(line[18:20], 2)
        day = fixed_integer(line[21:23], 2)
        nominal_date = date(year, month, day)
        hour = fixed_integer(line[24:26], 2)
        if not (hour <= 23 or hour == 99):
            raise ValueError("HOUR must be 00–23 or 99")
        release = line[27:31]
        if not re.fullmatch(r"[0-9]{4}", release):
            raise ValueError("RELTIME must contain four ASCII digits")
        rh, rm = int(release[:2]), int(release[2:])
        if release == "9999":
            precision = "unknown"
        elif rh <= 23 and rm == 99:
            precision = "hour"
        elif rh <= 23 and rm < 60:
            precision = "minute"
        else:
            raise ValueError("invalid RELTIME hour/minute")
        count = fixed_integer(line[32:36], 4)
    except ValueError as exc:
        raise ValueError(f"line {number}: malformed IGRA header: {exc}") from None
    return dict(station=line[1:12], utc=f"{nominal_date}T{hour:02}",
                nominal_hour_known=hour != 99, header_line=number, raw_header=line,
                release_hhmm=release, release_precision=precision, declared_levels=count)


def soundings(stream, on_error=None):
    """Yield checked launches. Optional diagnostics callback enables block recovery."""
    header, rows = None, []
    skipping = False

    def problem(message):
        if on_error is None:
            raise ValueError(message)
        on_error(message)

    def valid_count():
        if len(rows) == header["declared_levels"]:
            return True
        problem(f"header line {header['header_line']}: NUMLEV "
                f"{header['declared_levels']} but found {len(rows)}")
        return False

    for number, line in enumerate(stream, 1):
        line = line.rstrip("\r\n")
        if line.startswith("#"):
            if header and valid_count():
                yield header, rows
            header, rows, skipping = None, [], False
            try:
                header = decode_header(number, line)
            except ValueError as exc:
                problem(str(exc))
                skipping = True
        elif header:
            rows.append((number, line))
            if len(rows) > header["declared_levels"]:
                problem(f"line {number}: more records than NUMLEV for header line {header['header_line']}")
                header, rows, skipping = None, [], True
        elif not skipping:
            problem(f"line {number}: expected an IGRA sounding header")
            skipping = True
    if header and valid_count():
        yield header, rows


def parse_level(number, raw):
    record = dict(line=number, raw=raw, p_hpa=None, ratio=None, issues=[])
    if len(raw) < 39:
        # Prevent a truncated final field from becoming a plausible humidity.
        record["issues"].append("truncated_record")
    for key, start, end in [("pressure", 9, 15), ("temperature", 22, 27), ("depression", 34, 39)]:
        try:
            if len(raw) < end:
                raise ValueError
            value = fixed_integer(raw[start:end], end - start, signed=True)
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


def support_runs(slabs, records):
    """Coalesce touching unsupported slabs; keep links to the original ledger."""
    runs = []
    issues = {r["line"]: r["issues"] for r in records if r["issues"]}
    for kind, members in groupby(enumerate(slabs, 1), key=lambda item: item[1]["kind"]):
        entries = list(members)
        first_index, first = entries[0]
        last_index, last = entries[-1]
        run = dict(kind=kind, bottom_hpa=first["bottom_hpa"], top_hpa=last["top_hpa"],
                   depth_hpa=first["bottom_hpa"]-last["top_hpa"],
                   ledger_first=first_index, ledger_last=last_index)
        if kind == "integrated":
            run["pw_mm"] = math.fsum(s["pw_mm"] for _, s in entries)
        else:
            run["pw_mm"] = None
            run["reasons"] = sorted({s["reason"] for _, s in entries})
            run["source_lines"] = sorted({line for _, s in entries for line in s["source_lines"]})
            run["record_issues"] = {str(n): issues[n] for n in run["source_lines"] if n in issues}
        runs.append(run)
    return runs


def summarize(slabs):
    good = [s for s in slabs if s["kind"] == "integrated"]
    complete = len(good) == len(slabs)
    covered = math.fsum(s["bottom_hpa"] - s["top_hpa"] for s in good)
    total = math.fsum(s["pw_mm"] for s in good) if good else None
    return dict(status="complete" if complete else "partial" if good else "uncovered",
                covered_hpa=covered, supported_pw_mm=total, column_pw_mm=total if complete else None)


def report(header, rows, bottom, top, max_gap, breaks=()):
    records, knots = knots_from(rows)
    slabs = partition(knots, bottom, top, max_gap)
    overall = summarize(slabs)
    total = overall["supported_pw_mm"]
    if len(set(breaks)) != len(breaks) or any(not top < p < bottom for p in breaks):
        raise ValueError("band boundaries must be distinct and strictly inside the requested column")
    bounds = [bottom, *sorted(breaks, reverse=True), top]
    bands = []
    for lower, upper in zip(bounds, bounds[1:]):
        sub = partition(knots, lower, upper, max_gap) if breaks else slabs
        band = summarize(sub)
        pw, covered = band["supported_pw_mm"], band["covered_hpa"]
        band.update(bottom_hpa=lower, top_hpa=upper,
                    missing_hpa=math.fsum(s["bottom_hpa"]-s["top_hpa"] for s in sub if s["kind"] == "gap"),
                    mean_mixing_ratio_g_kg=(pw*G*10/covered if covered else None),
                    share_of_supported_pw=(pw/total if pw is not None and total else None))
        bands.append(band)
    return dict(launch=header, bottom_hpa=bottom, top_hpa=top, **overall,
                coverage_fraction=overall["covered_hpa"]/(bottom-top), max_gap_hpa=max_gap,
                bands=bands, support_runs=support_runs(slabs, records),
                method="Liquid Bolton e(Td), r=0.622e/(p-e), linear r(p), trapezoids / 9.80665",
                intervals=slabs, records=records)


def render(result):
    launch = result["launch"]
    print(f"{launch['station']}  {launch['utc']} UTC  |  {result['status'].upper()}")
    if not launch["nominal_hour_known"] or launch["release_precision"] != "minute":
        print(f"Nominal hour known: {launch['nominal_hour_known']}; "
              f"release {launch['release_hhmm']} ({launch['release_precision']})")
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


def display_pw(value):
    return "n/a" if value is None else f"{value:.4f}"


def render_diagnosis(result):
    print(f"{result['launch']['station']}  {result['launch']['utc']}  {result['status'].upper()}")
    print(f"Supported PW: {display_pw(result['supported_pw_mm'])} mm  |  "
          f"complete column: {display_pw(result['column_pw_mm'])} mm")
    launch = result["launch"]
    if not launch["nominal_hour_known"] or launch["release_precision"] != "minute":
        print(f"Nominal hour known: {launch['nominal_hour_known']}, "
              f"release {launch['release_hhmm']} ({launch['release_precision']})")
    print("bottom   top hPa   covered   missing hPa    supported mm   mean r g/kg   supported PW %")
    def display(value, precision=3):
        return "n/a" if value is None else f"{value:.{precision}f}"
    for band in result["bands"]:
        share = band["share_of_supported_pw"]
        print(f"{band['bottom_hpa']:7.2f}{band['top_hpa']:9.2f}{band['covered_hpa']:10.2f}"
              f"{band['missing_hpa']:13.2f}{display(band['supported_pw_mm']):>16}"
              f"{display(band['mean_mixing_ratio_g_kg']):>14}"
              f"{display(100*share if share is not None else None, 2):>17}")
    print("Coverage runs (ledger positions counted from 1):")
    for run in result["support_runs"]:
        detail = (f"{run['pw_mm']:.4f} mm" if run["kind"] == "integrated"
                  else f"{','.join(run['reasons'])}, source lines {run['source_lines']}")
        print(f"  {run['bottom_hpa']:g}–{run['top_hpa']:g} hPa  {run['kind']}  "
              f"ledger {run['ledger_first']}–{run['ledger_last']}  {detail}")
        for number, issues in run.get("record_issues", {}).items():
            print(f"    line {number}: {', '.join(issues)}")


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
    run.add_argument("--break-at", nargs="+", type=float, default=[], metavar="HPA",
                     help="interior boundaries for pressure-band moisture attribution")
    run.add_argument("--format", choices=["text", "json", "diagnosis"], default="text")
    for command in (listings, run):
        command.add_argument("--skip-invalid-launches", action="store_true",
                             help="report malformed blocks on stderr and resume at the next header")
    args = parser.parse_args()
    match = None
    try:
        with args.file.open(encoding="ascii") as stream:
            def warn(message):
                print("skipped:", message, file=sys.stderr)

            for header, rows in soundings(stream, warn if args.skip_invalid_launches else None):
                if args.command == "list":
                    fields = [header["station"], header["utc"], header["declared_levels"], header["header_line"]]
                    if not header["nominal_hour_known"]:
                        fields.append("nominal-hour-missing")
                    if header["release_precision"] != "minute":
                        fields.append("release-precision=" + header["release_precision"])
                    print(*fields)
                elif header["station"] == args.station and header["utc"] == args.utc:
                    if match:
                        raise ValueError("ambiguous station/hour in input")
                    match = header, rows
        if args.command == "integrate":
            if match is None:
                raise ValueError("station/hour not found; use list to inspect nominal UTC")
            result = report(*match, args.bottom, args.top, args.max_gap, args.break_at)
            if args.format == "json":
                print(json.dumps(result, indent=2, allow_nan=False))
            elif args.format == "diagnosis":
                render_diagnosis(result)
            else:
                render(result)
                if args.break_at:
                    render_diagnosis(result)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
