#!/usr/bin/env python3
"""Inspect IGC B fixes in recorder order. Standard library only."""
import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from statistics import median

VERSION = "3.0.0"
US = 1_000_000
DAY = 86400 * US
HOUR = 3600 * US
CORE = re.compile(r"B([0-9]{6})([0-9]{7})([NS])([0-9]{8})([EW])([AV])(-[0-9]{4}|[0-9]{5})(-[0-9]{4}|[0-9]{5})")
DATE = re.compile(r"H[FOP]DTE(?:DATE:|:)?([0-9]{2})([0-9]{2})([0-9]{2})(?:,[0-9]{1,2})?$")


def clock_text(tick):
    seconds, micro = divmod(tick % DAY, US)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02}:{m:02}:{s:02}" + (f".{micro:06}".rstrip("0") if micro else "")


def extension_time(record):
    """Return the 0-based TDS slice from the 1-based inclusive I record."""
    fields = record[3:]
    if not re.fullmatch(r"I[0-9]{2}(?:[0-9]{4}[A-Z0-9]{3})*", record) or len(fields) != int(record[1:3]) * 7:
        raise ValueError("invalid I record layout")
    tds = None
    used = set()
    for i in range(0, len(fields), 7):
        start, end = int(fields[i:i+2]), int(fields[i+2:i+4])
        indices = set(range(start, end + 1))
        if start < 36 or end < start or used & indices:
            raise ValueError("invalid I record field positions")
        if fields[i+4:i+7] == "TDS":
            if tds or end - start >= 6:
                raise ValueError("duplicate or oversized decimal time field")
            tds = slice(start - 1, end)
        used.update(indices)
    return tds


def coordinate_ok(digits, bound):
    degrees, minutes = int(digits[:-5]), int(digits[-5:])
    return minutes < 60000 and (degrees < bound or degrees == bound and minutes == 0)


@dataclass
class Fix:
    line: int
    clock_utc: str
    day_index: int | None
    utc: str | None
    order: str
    validity: str
    pressure_m: int
    gnss_m: int
    segment: int | None = None
    gnss_minus_pressure_m: int | None = None
    interval_s: float | None = None
    pressure_rate_mps: float | None = None
    gnss_rate_mps: float | None = None


def parse_fix(record, tds):
    match = CORE.match(record)
    if not match:
        raise ValueError("malformed 35-column B core")
    time, lat, _, lon, _, validity, pressure, gnss = match.groups()
    h, m, s = int(time[:2]), int(time[2:4]), int(time[4:])
    if h > 23 or m > 59 or s > 59:
        raise ValueError("clock outside UTC field range")
    if not coordinate_ok(lat, 90) or not coordinate_ok(lon, 180):
        raise ValueError("coordinate outside IGC field range")
    subsecond = 0
    if tds:
        digits = record[tds]
        if len(digits) != tds.stop - tds.start or not re.fullmatch("[0-9]+", digits):
            raise ValueError("missing or invalid declared TDS value")
        subsecond = int(digits.ljust(6, "0"))
    return (h * 3600 + m * 60 + s) * US + subsecond, validity, int(pressure), int(gnss)


def read_flight(path, gap, difference, rate=50):
    events, fixes, segments = [], [], []
    anchor = first = None
    initial_date = explicit_day = tds = segment = None
    declaration_line = None
    pending_date_line = None
    counts = Counter()
    digest = hashlib.sha256()

    def event(line, code, detail):
        events.append(dict(line=line, code=code, detail=detail))

    with path.open("rb") as stream:
        for line, raw in enumerate(stream, 1):
            digest.update(raw)
            record = raw.rstrip(b"\r\n").decode("latin1")
            if line == 1:
                record = record.removeprefix("\xef\xbb\xbf")
            if record.startswith(("HFDTE", "HODTE", "HPDTE")):
                match = DATE.fullmatch(record.strip())
                try:
                    if not match:
                        raise ValueError
                    d, m, y = map(int, match.groups())
                    stated_date = date((1900 if y >= 70 else 2000) + y, m, d)
                except ValueError:
                    event(line, "bad_date", "unusable date header")
                    continue
                if initial_date is None and anchor is not None:
                    raise ValueError(f"line {line}: first date header follows usable fixes; split or inspect this log")
                if explicit_day is not None and stated_date != initial_date + timedelta(days=explicit_day):
                    raise ValueError(f"line {line}: conflicting pending date header from line {pending_date_line}")
                pending_date_line = line
                initial_date = initial_date or stated_date
                explicit_day = (stated_date - initial_date).days
                if explicit_day < 0 or anchor is not None and explicit_day < anchor // DAY:
                    raise ValueError(f"line {line}: date header precedes accepted day")
                continue
            if record.startswith("I"):
                if counts["b_records"]:
                    raise ValueError(f"line {line}: late I record follows a B record")
                if declaration_line is not None:
                    raise ValueError(f"line {line}: duplicate I record; first declaration at line {declaration_line}")
                declaration_line = line
                try:
                    tds = extension_time(record)
                except ValueError as exc:
                    raise ValueError(f"line {line}: {exc}") from exc
                continue
            if not record.startswith("B"):
                continue
            counts["b_records"] += 1
            try:
                tod, validity, pressure, gnss = parse_fix(record, tds)
            except ValueError as exc:
                event(line, "malformed", str(exc))
                counts["malformed"] += 1
                segment = None
                continue
            day = explicit_day if explicit_day is not None else (anchor // DAY if anchor is not None else 0)
            has_header = explicit_day is not None
            explicit_day = None
            tick = day * DAY + tod
            order = "accepted"
            if anchor is not None:
                prev_tod = anchor % DAY
                if not has_header and prev_tod >= 23 * HOUR and tod < HOUR:
                    day += 1
                    tick += DAY
                    event(line, "rollover", "inferred UTC day transition")
                elif not has_header and day and prev_tod < HOUR and tod >= 23 * HOUR:
                    order = "ambiguous_late"
                elif tick <= anchor:
                    order = "duplicate" if tick == anchor else "out_of_order"
            counts[validity] += 1
            fix = Fix(line, clock_text(tod), day if order == "accepted" else None, None,
                      order, validity, pressure, gnss)
            fixes.append(fix)
            if order != "accepted":
                counts["quarantined"] += 1
                event(line, order, "excluded from time and altitude statistics")
                segment = None
                continue
            if initial_date:
                fix.utc = f"{initial_date + timedelta(days=day)}T{fix.clock_utc}Z"
            if anchor is not None and tick - anchor > gap * US:
                event(line, "gap", f"{(tick-anchor)/US:g} s since previous accepted fix")
                counts["gaps"] += 1
                segment = None
            first = tick if first is None else first
            previous_tick = anchor
            anchor = tick
            if validity == "V":
                event(line, "invalid_fix", "GNSS position invalid; raw altitude fields retained")
                segment = None
                continue
            if segment is None:
                segment = dict(id=len(segments)+1, first_line=line, last_line=line, fixes=0, span_s=0)
                segments.append(segment)
                segment_start = tick
            else:
                fix.interval_s = (tick - previous_tick) / US
            segment.update(last_line=line, fixes=segment["fixes"]+1, span_s=(tick-segment_start)/US)
            fix.segment = segment["id"]

    if not fixes:
        raise ValueError(f"no parseable B fixes ({counts['malformed']} malformed)")
    if not initial_date:
        event(None, "undated", "calendar date absent; use day_index and clock_utc")
    eligible = [fix for fix in fixes if fix.order == "accepted" and fix.validity == "A"]
    pressure_available = any(fix.pressure_m != 0 for fix in eligible)
    if eligible and not pressure_available:
        event(None, "zero_pressure_series", "all accepted A rows report zero pressure altitude; comparisons withheld")
    offsets = []
    flagged = []
    for fix in eligible:
        if pressure_available and fix.gnss_m != 0:
            delta = fix.gnss_m - fix.pressure_m
            fix.gnss_minus_pressure_m = delta
            offsets.append(delta)
            if abs(delta) >= difference:
                flagged.append(fix.line)
    # Rate intervals share a segment and have strictly positive elapsed time.
    # Test each channel independently so a GNSS dropout does not hide a usable pressure interval.
    rates = {}
    rate_flags = []
    for channel in ("gnss", "pressure"):
        checked = 0
        peak = None
        flagged_count = 0
        for before, after in zip(fixes, fixes[1:]):
            if after.interval_s is None:
                continue
            first_alt = getattr(before, channel + "_m")
            last_alt = getattr(after, channel + "_m")
            if (channel == "gnss" and 0 in (first_alt, last_alt)) or (channel == "pressure" and not pressure_available):
                continue
            signed_rate = (last_alt - first_alt) / after.interval_s
            setattr(after, channel + "_rate_mps", signed_rate)
            checked += 1
            magnitude = abs(signed_rate)
            peak = magnitude if peak is None else max(peak, magnitude)
            # Match the strict threshold in exact recorder microseconds.
            interval_us = round(after.interval_s * US)
            if abs(last_alt - first_alt) * US > rate * interval_us:
                flagged_count += 1
                rate_flags.append(dict(channel=channel, first_line=before.line, last_line=after.line,
                                       interval_s=after.interval_s, rate_mps=signed_rate))
        rates[channel] = dict(intervals=checked, max_abs_mps=peak, flagged_intervals=flagged_count)
    rate_flags.sort(key=lambda issue: (issue["last_line"], issue["channel"]))
    summary = dict(b_records=counts["b_records"], parsed_A=counts["A"], parsed_V=counts["V"],
                   malformed=counts["malformed"], quarantined=counts["quarantined"],
                   accepted=len(fixes)-counts["quarantined"], gaps=counts["gaps"],
                   valid_segments=len(segments), record_span_s=(anchor-first)/US,
                   covered_A_span_s=sum(x["span_s"] for x in segments),
                   comparable_fixes=len(offsets), median_gnss_minus_pressure_m=median(offsets) if offsets else None,
                   max_abs_difference_m=max(map(abs, offsets), default=None), flagged_fixes=len(flagged), rates=rates)
    audit = dict(schema_version=2, tool_version=VERSION, input_sha256=digest.hexdigest(),
                 start_date=initial_date.isoformat() if initial_date else None,
                 settings=dict(gap_s=gap, difference_m=difference, rate_mps=rate),
                 summary=summary, segments=segments, events=events, flagged_lines=flagged, rate_flags=rate_flags)
    return audit, fixes


def export(audit, fixes, destination):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp) / "audit"
        staged.mkdir()
        (staged / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        with (staged / "fixes.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=Fix.__dataclass_fields__)
            writer.writeheader()
            writer.writerows(asdict(fix) for fix in fixes)
        staged.rename(destination)


def main(argv=None):
    cli = argparse.ArgumentParser(description="Audit a local IGC flight log in recorder order.")
    cli.add_argument("log", type=Path)
    cli.add_argument("--out", type=Path, help="create a new directory containing audit.json and fixes.csv")
    cli.add_argument("--gap", type=int, default=30, metavar="SECONDS", help="split intervals strictly longer than this (default 30)")
    cli.add_argument("--difference", type=int, default=100, metavar="METRES", help="flag absolute offsets at or above this value (default 100)")
    cli.add_argument("--rate", type=int, default=50, metavar="MPS", help="flag within-segment absolute vertical rates strictly above this value (default 50)")
    cli.add_argument("--json", action="store_true", help="print machine-readable audit instead of the digest")
    cli.add_argument("--version", action="version", version=VERSION)
    args = cli.parse_args(argv)
    if min(args.gap, args.difference, args.rate) < 1:
        cli.error("thresholds must be positive")
    try:
        audit, fixes = read_flight(args.log, args.gap, args.difference, args.rate)
        if args.out:
            export(audit, fixes, args.out)
    except (OSError, ValueError) as exc:
        cli.exit(2, f"daybook: {exc}\n")
    if args.json:
        print(json.dumps(audit, indent=2))
        return
    s = audit["summary"]
    print(f"THERMAL DAYBOOK   {audit['start_date'] or 'undated'}   UTC")
    print(f"Recorder span {s['record_span_s']:g} s   •   covered A intervals {s['covered_A_span_s']:g} s")
    print(f"{s['b_records']} B rows   {s['parsed_A']} A / {s['parsed_V']} V   {s['malformed']} malformed   {s['quarantined']} time-quarantined")
    print(f"{s['valid_segments']} valid runs   {s['gaps']} recording gaps > {args.gap} s")
    print(f"GNSS − pressure   {s['comparable_fixes']} pairs   median {s['median_gnss_minus_pressure_m']} m   peak |Δ| {s['max_abs_difference_m']} m" if s['comparable_fixes'] else "GNSS − pressure   no comparable pairs")
    print(f"{s['flagged_fixes']} fixes at |Δ| ≥ {args.difference} m")
    for channel, check in s["rates"].items():
        peak = "—" if check["max_abs_mps"] is None else f"{check['max_abs_mps']:.2f}"
        print(f"{channel.upper()} rate   {check['intervals']} intervals   peak |rate| {peak} m/s   {check['flagged_intervals']} above {args.rate} m/s")
    for event in audit["events"][:12]:
        print(f"  {event['line'] or 'log':>5}   {event['code']:<20} {event['detail']}")
    if len(audit["events"]) > 12:
        print(f"  … {len(audit['events']) - 12} further events in JSON")
    if args.out:
        print(f"Wrote {args.out}/audit.json and fixes.csv")


if __name__ == "__main__":
    main()
