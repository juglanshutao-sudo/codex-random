#!/usr/bin/env python3
"""Audit RINEX 3 observation epochs against a fixed nominal sampling grid."""
import argparse
from collections import Counter
import csv
import json
from itertools import pairwise
from pathlib import Path
import shutil
import sys
import tempfile
import zlib

from rinex import InputError, decimal_seconds, iso, iso_parse, parse, seconds

SEGMENTS = ("state", "position", "first_slot", "last_slot", "slot_count", "nominal_seconds")
ANOMALIES = ("kind", "line", "observed", "flag", "record_count", "nearest_slot", "offset_seconds", "related_line")


def body_cadence(time_lines, step, tolerance, notices):
    """Summarize actual consecutive spacings independently of the selected grid."""
    ordered = sorted(time_lines)
    frequencies = Counter()
    examples = {}
    for earlier, later in pairwise(ordered):
        delta = later - earlier
        frequencies[delta] += 1
        if delta not in examples:
            examples[delta] = [time_lines[earlier], time_lines[later]]
    ranked = sorted(frequencies, key=lambda delta: (-frequencies[delta], delta))
    peak = frequencies[ranked[0]] if ranked else 0
    ties = sum(n == peak for n in frequencies.values())
    mode = ranked[0] if ties == 1 else None
    pair_count = max(0, len(ordered) - 1)
    # Consecutive on-grid times can differ by up to twice the allowed jitter.
    if (mode is not None and pair_count >= 3 and 2 * peak > pair_count
            and abs(mode - step) > 2 * tolerance):
        notices.append(f"Most common observed spacing is {decimal_seconds(mode)} s "
                       f"({peak}/{pair_count} file pairs); verify schedule and possible gaps.")
    return {
        "distinct_times": len(ordered),
        "pair_count": pair_count,
        "distinct_spacings": len(frequencies),
        "exact_selected_interval_pairs": frequencies[step],
        "unique_mode_seconds": decimal_seconds(mode) if mode is not None else None,
        "tied_modes": ties,
        "most_common": [{"seconds": decimal_seconds(dt), "pairs": frequencies[dt],
                         "example_lines": examples[dt]} for dt in ranked[:5]],
    }


def audit(info, interval=None, tolerance="0", start=None, end=None):
    step = info.interval if interval is None else seconds(interval)
    if not step:
        raise InputError("positive --interval required when INTERVAL is missing or zero")
    tol = seconds(tolerance)
    if tol * 2 >= step:
        raise InputError("tolerance must be strictly less than half of the interval")
    if (start is None) != (end is None):
        raise InputError("--start and --end must be supplied together")
    scale = info.scale

    def stamp(t):
        return iso(t, scale)

    observed = [f.time for f in info.frames if f.flag < 2 and f.count > 0]
    first, last = (min(observed), max(observed)) if observed else (None, None)
    planned = start is not None
    if planned:
        origin, finish = iso_parse(start, scale), iso_parse(end, scale)
    elif observed:
        origin, finish = first, last
    else:
        raise InputError("no nonempty observation epochs; supply a planned --start and --end")
    if finish < origin:
        raise InputError("window end precedes start")
    # In observed-span mode a slightly early last record can still fill its slot.
    top = (finish - origin + (0 if planned else tol)) // step
    slots = top + 1
    filled, seen_times, anomalies = {}, {}, []
    counts = Counter()
    prev = None

    def mark(kind, frame, reference=None, delta=None, related=""):
        counts[kind] += 1
        anomalies.append((kind, frame.line, stamp(frame.time), frame.flag, frame.count,
                          stamp(reference), "" if delta is None else decimal_seconds(delta), related))

    for frame in info.frames:
        time = frame.time
        if frame.flag > 1:
            mark("event", frame)
            continue
        if frame.flag == 1:
            mark("power_failure", frame)
        if frame.count == 0:
            mark("empty_epoch", frame)
            continue
        if prev is not None and time < prev.time:
            mark("out_of_order", frame, related=prev.line)
        prev = frame
        if time in seen_times:
            mark("repeat_time", frame, related=seen_times[time])
        else:
            seen_times[time] = frame.line

        # Clamp to the actual scheduled endpoints. A half-step tie picks earlier
        # for diagnostics only; tolerance validation prevents accepting a tie.
        q, r = divmod(time - origin, step)
        idx = min(top, max(0, q + (2 * r > step)))
        nominal = origin + idx * step
        delta = time - nominal
        if abs(delta) <= tol:
            if idx in filled:
                mark("duplicate_slot", frame, nominal, delta, filled[idx])
            else:
                filled[idx] = frame.line
        elif time < origin or time > finish:
            mark("outside_window", frame, nominal, delta)
        else:
            mark("off_grid", frame, nominal, delta)

    segments = []

    def run(covered, a, b):
        if covered:
            pos = "observed"
        elif a == 0 and b == top:
            pos = "whole"
        elif a == 0:
            pos = "leading"
        elif b == top:
            pos = "trailing"
        else:
            pos = "interior"
        count = b - a + 1
        segments.append(("covered" if covered else "missing", pos, stamp(origin + a * step),
                         stamp(origin + b * step), count, decimal_seconds(count * step)))

    used = sorted(filled)
    cursor = i = 0
    while i < len(used):
        a = b = used[i]
        if cursor < a:
            run(False, cursor, a - 1)
        i += 1
        while i < len(used) and used[i] == b + 1:
            b = used[i]
            i += 1
        run(True, a, b)
        cursor = b + 1
    if cursor < slots:
        run(False, cursor, top)

    notices = info.notices.copy()
    if interval is not None and info.interval is not None and step != info.interval:
        notices.append("Requested interval differs from initial header INTERVAL.")
    if info.header_first is not None and first != info.header_first:
        notices.append("TIME OF FIRST OBS differs from the first nonempty observation.")
    if info.header_last is not None and last != info.header_last:
        notices.append("TIME OF LAST OBS differs from the last nonempty observation.")
    cadence = body_cadence(seen_times, step, tol, notices)
    summary = dict(schema_version=2, marker=info.marker, rinex_version=info.version, time_system=scale,
                   sha256_uncompressed=info.digest, mode="planned" if planned else "observed_span",
                   interval_seconds=decimal_seconds(step), tolerance_seconds=decimal_seconds(tol),
                   interval_source="argument" if interval is not None else "header",
                   window_start=stamp(origin), window_end=stamp(finish), last_slot=stamp(origin + top * step),
                   first_observation=stamp(first), last_observation=stamp(last),
                   header_first=stamp(info.header_first), header_last=stamp(info.header_last),
                   header_interval_seconds=None if info.interval is None else decimal_seconds(info.interval),
                   frames=len(info.frames), flags=dict(sorted(Counter(f.flag for f in info.frames).items())),
                   nonempty_observations=len(observed), expected_slots=slots, covered_slots=len(filled),
                   missing_slots=slots-len(filled), coverage_percent=round(100*len(filled)/slots, 6),
                   missing_runs=sum(row[0] == "missing" for row in segments),
                   counts={k: counts[k] for k in ("event", "power_failure", "empty_epoch", "out_of_order",
                                                   "repeat_time", "duplicate_slot", "off_grid", "outside_window")},
                   file_cadence=cadence, notices=notices)
    return summary, segments, anomalies


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def export(dest, summary, segments, anomalies):
    if dest.exists() or dest.is_symlink():
        raise InputError(f"output already exists: {dest}; choose a new directory")
    stage = Path(tempfile.mkdtemp(prefix=".epoch-ribbon-", dir=dest.parent))
    try:
        (stage / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_csv(stage / "segments.csv", SEGMENTS, segments)
        write_csv(stage / "gaps.csv", SEGMENTS, (s for s in segments if s[0] == "missing"))
        write_csv(stage / "anomalies.csv", ANOMALIES, anomalies)
        stage.rename(dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path, help="RINEX 3 OBS, plain text or gzip")
    p.add_argument("--interval", help="nominal interval in seconds (default: header INTERVAL)")
    p.add_argument("--tolerance", default="0", help="maximum absolute timing error, seconds (default: 0)")
    p.add_argument("--start", help="first scheduled slot in file time system, ISO date and time")
    p.add_argument("--end", help="inclusive planned window end, in the same time system")
    p.add_argument("--out", type=Path, help="create report in a new directory (parent must exist)")
    args = p.parse_args(argv)
    try:
        data = parse(args.file)
        summary, segments, anomalies = audit(data, args.interval, args.tolerance, args.start, args.end)
        if args.out:
            export(args.out, summary, segments, anomalies)
    except (ValueError, OSError, EOFError, zlib.error) as exc:
        print(f"epoch-ribbon: {exc}", file=sys.stderr)
        return 2
    print(f"{summary['marker'] or '(unnamed)'} | RINEX {summary['rinex_version']} | {summary['time_system']}")
    print(f"{summary['mode']}  {summary['window_start']} .. {summary['window_end']}")
    print(f"{summary['interval_seconds']} s grid, +/-{summary['tolerance_seconds']} s")
    print(f"Coverage {summary['covered_slots']}/{summary['expected_slots']} ({summary['coverage_percent']:.3f}%)")
    print(f"Missing {summary['missing_slots']} slots across {summary['missing_runs']} runs")
    cadence = summary["file_cadence"]
    if cadence["unique_mode_seconds"] is not None:
        print(f"Most common file spacing: {cadence['unique_mode_seconds']} s "
              f"({cadence['most_common'][0]['pairs']}/{cadence['pair_count']} consecutive pairs)")
    for key, count in summary["counts"].items():
        if count:
            print(f"{key:>16}  {count}")
    gaps = [row for row in segments if row[0] == "missing"]
    for _, pos, left, right, count, _ in sorted(gaps, key=lambda s: -s[4])[:3]:
        print(f"  {pos:<8} {left} .. {right}  ({count} slots)")
    for note in summary["notices"]:
        print(f"Notice: {note}")
    if args.out:
        print(f"Report: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
