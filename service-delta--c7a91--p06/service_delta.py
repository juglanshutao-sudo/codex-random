#!/usr/bin/env python3
"""Compare local fixed-departure GTFS schedules on inclusive service dates."""
import argparse
import csv
import json
import os
import shutil
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from zipfile import BadZipFile
from core import cancel, clock
from feed import Feed

SUMMARY = ("date", "route", "direction", "status", "before", "after", "matched", "removed", "added", "net")
DETAIL = ("date", "route", "direction", "action", "side", "departure", "seconds", "trip_id", "service_id",
          "trip_line", "first_stop", "stop_sequence", "stop_time_line", "calendar", "same_service_other_feed")
ISSUE = ("date", "route", "direction", "side", "trip_id", "reason", "source_line")
COVERAGE = ("date", "before", "after", "status")


def attribution(feed, other, day, side, action, timestamp, trip_id):
    trip = feed.trips[trip_id]
    active, source = other.decision(trip.service, day)
    return dict(date=day.isoformat(), route=trip.route, direction=trip.direction, action=action, side=side,
                departure=clock(timestamp), seconds=timestamp, trip_id=trip_id, service_id=trip.service,
                trip_line=trip.line, first_stop=trip.first_stop, stop_sequence=trip.first_sequence,
                stop_time_line=trip.stop_line, calendar=feed.decision(trip.service, day)[1],
                same_service_other_feed={"active": active, "source": source} if source else None)


def cancellation_keys(feed, trips, by_origin):
    for ident in trips:
        trip = feed.trips[ident]
        key = (trip.departure, trip.first_stop) if by_origin else trip.departure
        yield key, ident


def compare(left, right, first, last, by_origin=False):
    if first > last:
        raise ValueError("start must be on or before end")
    if left.timezones and right.timezones and left.timezones != right.timezones:
        raise ValueError("agency timezones differ; service clock values cannot be compared")
    coverage, summary, changes, issues = [], [], [], []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        before, after = [f.start <= day <= f.end for f in (left, right)]
        status = {(True, True): "overlap", (True, False): "before_only",
                  (False, True): "after_only", (False, False): "outside_both"}[before, after]
        coverage.append(dict(date=day.isoformat(), before=before, after=after, status=status))
        if status != "overlap":
            continue
        a_groups, b_groups = left.groups(day), right.groups(day)
        for route, direction in sorted(a_groups.keys() | b_groups.keys()):
            a, b = a_groups.get((route, direction), []), b_groups.get((route, direction), [])
            prefix = dict(date=day.isoformat(), route=route, direction=direction)
            incomplete = False
            for side, feed, ids in (("before", left, a), ("after", right, b)):
                for trip_id in sorted(ids):
                    trip = feed.trips[trip_id]
                    reason = trip.reason
                    source = trip.reason_line
                    if by_origin and not reason and not trip.first_stop:
                        reason, source = "missing first stop_id (stop_times.txt)", trip.stop_line
                    if reason:
                        issues.append(dict(**prefix, side=side, trip_id=trip_id, reason=reason,
                                           source_line=source))
                        incomplete = True
            if incomplete:
                summary.append(dict(**prefix, status="unsupported", before=None, after=None, matched=None,
                                    added=None, removed=None, net=None))
                continue
            matched, removed, added = cancel(cancellation_keys(left, a, by_origin),
                                             cancellation_keys(right, b, by_origin))
            summary.append(dict(**prefix, status="compared", before=len(a), after=len(b), matched=matched,
                                removed=len(removed), added=len(added), net=len(b)-len(a)))
            for side, feed, other, action, records in (("before", left, right, "removed", removed),
                                                       ("after", right, left, "added", added)):
                for _, trip_id in records:
                    timestamp = feed.trips[trip_id].departure
                    changes.append(attribution(feed, other, day, side, action, timestamp, trip_id))
    complete = all(r["status"] == "overlap" for r in coverage) and not issues
    scope = "route_id + direction_id + first stop departure on service date"
    if by_origin:
        scope += " + first stop_id"
    return dict(schema_version=1, scope=scope,
                fully_comparable=complete, inputs={"before": left.meta, "after": right.meta},
                coverage=coverage, summary=summary, changes=changes, issues=issues)


def write_report(report, dest):
    """Create a report as a directory transaction, never append to earlier output."""
    if dest.exists():
        raise ValueError(f"output already exists: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".service-delta-", dir=dest.parent))
    try:
        with (stage/"report.json").open("w", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        for table, fields in (("coverage", COVERAGE), ("summary", SUMMARY), ("changes", DETAIL), ("issues", ISSUE)):
            with (stage/f"{table}.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fields, lineterminator="\n")
                writer.writeheader()
                for row in report[table]:
                    writer.writerow({key: json.dumps(val, ensure_ascii=False) if isinstance(val, dict) else val
                                     for key, val in row.items()})
        os.rename(stage, dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="old GTFS directory or ZIP with files at its root")
    parser.add_argument("after", type=Path, help="new GTFS directory or ZIP")
    parser.add_argument("--start", required=True, type=date.fromisoformat, help="inclusive YYYY-MM-DD")
    parser.add_argument("--end", required=True, type=date.fromisoformat, help="inclusive YYYY-MM-DD")
    parser.add_argument("--out", required=True, type=Path, help="new report directory")
    parser.add_argument("--by-origin", action="store_true", help="also match the first stop_id; IDs must be stable between versions")
    parser.add_argument("--require-complete", action="store_true", help="exit 3 after writing a partial report")
    args = parser.parse_args(argv)
    try:
        if args.start > args.end or args.out.exists():
            raise ValueError("start must precede or equal end and output directory must be new")
        feeds = []
        for path in (args.before, args.after):
            try:
                feeds.append(Feed(path))
            except (OSError, ValueError, BadZipFile, UnicodeError, csv.Error) as err:
                raise ValueError(f"{path}: {err}") from err
        report = compare(*feeds, args.start, args.end, by_origin=args.by_origin)
        write_report(report, args.out)
    except (ValueError, OSError, BadZipFile, csv.Error) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    overview = {"fully_comparable": report["fully_comparable"], "days": len(report["coverage"]),
                "compared_groups": sum(r["status"] == "compared" for r in report["summary"]),
                "unsupported_groups": sum(r["status"] == "unsupported" for r in report["summary"]),
                "changes": len(report["changes"]), "out": str(args.out)}
    print(json.dumps(overview, ensure_ascii=False))
    return 3 if args.require_complete and not report["fully_comparable"] else 0


if __name__ == "__main__":
    sys.exit(main())
