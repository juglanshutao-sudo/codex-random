#!/usr/bin/env python3
"""Audit USGS continuous observation snapshots. Python 3.10+, IANA tzdata."""
import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
import re
import sys
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from source_scope import page_links, resolve_scope

UTC = timezone.utc
IDS = ("monitoring_location_id", "time_series_id", "parameter_code", "statistic_id")
FIELDS = ("value", "unit_of_measure", "approval_status", "qualifier", "last_modified", "method_category")
REQUIRED = (*IDS, "time", *FIELDS[:-1])
STAMP = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")
LEDGER = (*IDS, "utc", "local", "fold", *FIELDS, "original_time", "feature_id", "source_row", "source", "sha256")
SIDES = ("source", "sha256", "source_row", "feature_id", "original_time", *FIELDS)


def instant(text):
    if not isinstance(text, str) or not STAMP.fullmatch(text) or text.endswith("-00:00"):
        raise ValueError(f"expected offset-bearing timestamp (maximum 6 fractional digits), got {text!r}")
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC)


def zulu(dt):
    return dt.isoformat().replace("+00:00", "Z")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def flags(value, is_csv):
    if value is None or value == "":
        return ()
    if is_csv:
        value = [item.strip() for item in value.split(",")]
    if not isinstance(value, list) or not all(isinstance(s, str) and s.strip() for s in value):
        raise ValueError("expected qualifier array (USGS CSV uses comma-separated codes)")
    return tuple(value)


@dataclass(frozen=True)
class Reading:
    series: tuple
    utc: datetime
    source: str
    digest: str
    row: int
    fid: str
    original: str
    value: str | None
    unit: str
    approval: str
    tags: tuple
    modified: str
    method: str

    def ledger(self, zone):
        local = self.utc.astimezone(zone)
        return dict(zip(IDS, self.series), utc=zulu(self.utc), local=local.isoformat(), fold=local.fold,
                    value=self.value, unit_of_measure=self.unit, approval_status=self.approval,
                    qualifier=compact(self.tags), last_modified=self.modified, method_category=self.method,
                    original_time=self.original, feature_id=self.fid, source_row=self.row,
                    source=self.source, sha256=self.digest)


def extract(text, doc, is_csv):
    if is_csv:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("missing or duplicate CSV header")
        missing = set(REQUIRED) - set(reader.fieldnames)
        if missing:
            raise ValueError("missing CSV columns: " + ", ".join(sorted(missing)))
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"CSV line {reader.line_num}: wrong field count")
            yield reader.line_num, row.get("id", ""), row
        return
    for idx, feature in enumerate(doc["features"], 1):
        if not isinstance(feature, dict) or feature.get("type") != "Feature" or not isinstance(feature.get("properties"), dict):
            raise ValueError(f"feature {idx}: missing properties")
        yield idx, feature.get("id", ""), feature["properties"]


@dataclass
class Snapshot:
    rows: dict
    name: str
    digest: str
    scope: object


def load_snapshot(path, manifest):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    result = {}
    is_csv = path.suffix.lower() == ".csv"
    text = raw.decode("utf-8-sig")
    doc = {} if is_csv else json.loads(text)
    if not is_csv:
        if not isinstance(doc, dict) or doc.get("type") != "FeatureCollection" or not isinstance(doc.get("features"), list):
            raise ValueError("expected GeoJSON FeatureCollection")
        page_links(doc)
    for idx, fid, p in extract(text, doc, is_csv):
        try:
            missing = set(REQUIRED) - set(p)
            if missing:
                raise ValueError("missing fields: " + ", ".join(sorted(missing)))
            series = tuple(p[k] for k in IDS)
            if not all(isinstance(s, str) and s.strip() for s in series):
                raise ValueError("missing series identity")
            for field in ("value", "unit_of_measure", "approval_status", "last_modified", "method_category"):
                if p.get(field) is not None and not isinstance(p[field], str):
                    raise ValueError(f"{field} must be a string or null")
            utc = instant(p["time"])
            if p["last_modified"]:
                instant(p["last_modified"])
            key = (series, utc)
            if key in result:
                raise ValueError(f"duplicate UTC identity; earlier row {result[key].row}")
            result[key] = Reading(series, utc, path.name, digest, idx, fid, p["time"], p["value"] or None,
                                  p["unit_of_measure"] or "", p["approval_status"] or "",
                                  flags(p["qualifier"], is_csv), p["last_modified"] or "", p.get("method_category") or "")
        except ValueError as exc:
            raise ValueError(f"{path.name}:{idx}: {exc}") from exc
    scope = resolve_scope(doc, digest, manifest, instant)
    if scope and any(not scope.start <= t < scope.stop for _, t in result):
        raise ValueError("observation outside its declared source query window")
    return Snapshot(result, path.name, digest, scope)


def numeric(text):
    try:
        value = Decimal(text)
        return value if value.is_finite() else None
    except (TypeError, InvalidOperation):
        return None


def changes(a, b):
    found = []
    if a.value != b.value:
        av, bv = numeric(a.value), numeric(b.value)
        found.append("precision_text" if av is not None and av == bv else "value")
    for field, label in [("unit", "unit"), ("approval", "approval"), ("method", "method")]:
        if getattr(a, field) != getattr(b, field):
            found.append(label)
    if set(a.tags) != set(b.tags):
        found.append("qualifier")
    if (a.modified and instant(a.modified)) != (b.modified and instant(b.modified)):
        found.append("refreshed")
    return found


def table(columns, rows, stream=None):
    writer = csv.DictWriter(sys.stdout if stream is None else stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def difference(before, after, args, zone):
    scopes = (before.scope, after.scope)
    common = all(scopes)
    start, stop = args.start, args.end
    if common:
        left, right = scopes
        if left.filters != right.filters:
            raise ValueError("source selection filters differ; no common population is proven")
        start = max(t for t in (start, left.start, right.start) if t is not None)
        stop = min(t for t in (stop, left.stop, right.stop) if t is not None)
        if start >= stop:
            raise ValueError("source query windows do not overlap inside the requested interval")
        if (left.start, left.stop) != (right.start, right.stop):
            print(f"Comparing common source interval [{zulu(start)}, {zulu(stop)}).", file=sys.stderr)
    before, after = before.rows, after.rows
    columns = (*IDS, "utc", "local", "changes", *(side + "_" + k for side in ("before", "after") for k in SIDES))
    def rows():
        for series, utc in sorted(before.keys() | after.keys()):
            if start is not None and not start <= utc < stop:
                continue
            a, b = before.get((series, utc)), after.get((series, utc))
            diff = changes(a, b) if a and b else ["added" if b else "removed"]
            if not common and (a is None or b is None):
                diff = ["after_only_unverified" if b else "before_only_unverified"]
            if diff or args.show_unchanged:
                row = dict(zip(IDS, series), utc=zulu(utc), local=utc.astimezone(zone).isoformat(),
                           changes="|".join(diff) or "unchanged")
                for side, obs in (("before", a), ("after", b)):
                    if obs:
                        record = obs.ledger(zone)
                        row.update({side + "_" + k: record[k] for k in SIDES})
                yield row
    table(columns, rows())


def day_start(day, zone):
    return datetime.combine(day, time.min, zone).astimezone(UTC)


def coverage(snapshot, args, zone):
    """Grid slots are absolute instants stepped from each local day's start."""
    step = timedelta(minutes=args.minutes)
    phase = timedelta(minutes=args.phase_minutes)
    expected_ids = {tuple(ids) for ids in args.expect_series}
    if any(not all(s.strip() for s in key) for key in expected_ids):
        raise ValueError("expected series requires four nonempty identifiers")
    if snapshot.scope:
        for field, values in snapshot.scope.filters:
            if expected_ids and (field not in IDS or len(values) != 1):
                raise ValueError("expected-series audit requires simple identity filters in the source query")
            if expected_ids and any(key[IDS.index(field)] != values[0] for key in expected_ids):
                raise ValueError(f"expected series excluded by source query filter {field}")
    by_series = {key: {} for key in expected_ids}
    for obs in snapshot.rows.values():
        if expected_ids and obs.series not in expected_ids:
            continue
        days = by_series.setdefault(obs.series, {})
        if args.start <= obs.utc < args.end:
            days.setdefault(obs.utc.astimezone(zone).date(), {})[obs.utc] = obs
    first = args.start.astimezone(zone).date()
    last = (args.end - timedelta(microseconds=1)).astimezone(zone).date()
    if (last-first).days > 3660:
        raise ValueError("single coverage run supports at most 3661 local dates")
    summaries, gaps, off_grid, details = [], [], [], []
    required_tags = set(args.qualifier)

    def qualifies(row):
        return (args.approval is None or row.approval == args.approval) and required_tags <= set(row.tags)

    scope = snapshot.scope
    def queried(t):
        return scope is None or scope.start <= t < scope.stop
    for series, observed in sorted(by_series.items()):
        day = first
        while day <= last:
            start = day_start(day, zone)
            stop = day_start(day + timedelta(days=1), zone)
            slots = []
            cursor = start + phase if args.anchor is None else start + (args.anchor - start) % step
            while cursor < stop:
                slots.append(cursor)
                cursor += step
            requested = [s for s in slots if args.start <= s < args.end]
            expected = [s for s in requested if queried(s)]
            current = {t: row for t, row in observed.get(day, {}).items() if queried(t)}
            extra = sorted(current.keys() - set(expected))
            missing = [s for s in expected if s not in current]
            nulls = sum(t in current and current[t].value is None for t in expected)
            units = sorted({obs.unit for obs in current.values()})
            base = dict(zip(IDS, series), date=day.isoformat(), zone=zone.key)
            if args.report == "off-grid":
                off_grid.extend(current[t].ledger(zone) for t in extra)
            if args.report == "slots":
                for t in expected:
                    row = current.get(t)
                    local = t.astimezone(zone)
                    details.append(dict(base, utc=zulu(t), local=local.isoformat(), fold=local.fold,
                                        state="present" if row else "missing",
                                        qualifies=int(qualifies(row)) if row else "",
                                        value=row.value if row else "", unit=row.unit if row else "",
                                        approval=row.approval if row else "", qualifier=compact(row.tags) if row else "",
                                        source_row=row.row if row else "", source=snapshot.name, sha256=snapshot.digest))
            for t in (missing if args.report == "gaps" else ()):
                if gaps and gaps[-1]["_series"] == series and gaps[-1]["date"] == base["date"] and gaps[-1]["_last"] + step == t:
                    gaps[-1]["last_missing_utc"] = zulu(t)
                    gaps[-1]["slots"] += 1
                    gaps[-1]["_last"] = t
                else:
                    gaps.append(dict(base, first_missing_utc=zulu(t), last_missing_utc=zulu(t), slots=1, _series=series, _last=t))
            observed_slots = len(expected) - len(missing)
            qualified = sum(qualifies(current[t]) for t in expected if t in current)
            summaries.append(dict(base, qualifying=qualified, excluded_by_filter=observed_slots-qualified, day_hours=(stop-start).total_seconds()/3600, day_slots=len(slots),
                                  window_slots=len(expected), outside_window=len(slots)-len(requested),
                                  outside_query=len(requested)-len(expected),
                                  present=observed_slots, missing=len(missing), null_values=nulls,
                                  off_grid=len(extra), units=compact(units),
                                  present_pct=round(100*observed_slots/len(expected), 3) if expected else ""))
            day += timedelta(days=1)
    if args.report == "gaps":
        for row in gaps:
            del row["_series"], row["_last"]
        return (*IDS, "date", "zone", "first_missing_utc", "last_missing_utc", "slots"), gaps
    if args.report == "off-grid":
        return LEDGER, off_grid
    if args.report == "slots":
        return (*IDS, "date", "zone", "utc", "local", "fold", "state", "qualifies", "value", "unit",
                "approval", "qualifier", "source_row", "source", "sha256"), details
    return (*IDS, "date", "zone", "day_hours", "day_slots", "window_slots", "outside_window",
            "outside_query", "present", "missing", "qualifying", "excluded_by_filter", "null_values", "off_grid", "units", "present_pct"), summaries


def deliver_coverage(snapshot, args, zone):
    if args.receipt and args.receipt.resolve() in {args.snapshot.resolve(), args.sources.resolve()}:
        raise ValueError("receipt path aliases an input")
    columns, rows = coverage(snapshot, args, zone)
    text = io.StringIO()
    table(columns, rows, text)
    output = text.getvalue().encode("utf-8")
    receipt = dict(version=3, source=snapshot.name, sha256=snapshot.digest, zone=zone.key,
                   start=zulu(args.start), end_exclusive=zulu(args.end), cadence_minutes=args.minutes,
                   phase_minutes=args.phase_minutes, anchor_utc=zulu(args.anchor) if args.anchor else None,
                   expected_series=args.expect_series, approval=args.approval, qualifiers=args.qualifier,
                   schedule_evidence=args.schedule_evidence, report=args.report, data_rows=len(rows),
                   source_query=snapshot.scope.record() if snapshot.scope else None,
                   scope_basis="source query intersected with declared window" if snapshot.scope else "operator-declared window",
                   csv_sha256=hashlib.sha256(output).hexdigest())
    if args.receipt:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.receipt.parent,
                                         prefix=".gage-", delete=False) as tmp:
            tmp.write(json.dumps(receipt, indent=2) + "\n")
        try:
            os.replace(tmp.name, args.receipt)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    else:
        print(compact(receipt), file=sys.stderr)
    sys.stdout.buffer.write(output)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    obs = sub.add_parser("ledger", help="source-linked readings with local time and fold")
    obs.add_argument("--approval")
    obs.add_argument("--qualifier", action="append", default=[], help="require every named code (repeatable)")
    df = sub.add_parser("diff", help="compare snapshot membership and field revisions")
    df.add_argument("--show-unchanged", action="store_true")
    cv = sub.add_parser("coverage", help="audit declared cadence over an explicit [start,end) window")
    cv.add_argument("--minutes", type=int, required=True)
    cv.add_argument("--phase-minutes", type=int, default=0, help="offset of first daily slot from local midnight")
    cv.add_argument("--report", choices=("days", "gaps", "off-grid", "slots"), default="days")
    cv.add_argument("--expect-series", nargs=4, action="append", default=[], metavar=IDS,
                    help="select and expect site, series, parameter, statistic even in an empty delivery; repeat to add")
    cv.add_argument("--anchor", type=instant, help="known absolute schedule tick; continue that cadence across midnights")
    cv.add_argument("--schedule-evidence", help="origin of the declared sampling schedule; retained in the receipt")
    cv.add_argument("--approval", help="count present slots with this approval as qualifying")
    cv.add_argument("--qualifier", action="append", default=[], help="require each named tag for qualifying coverage")
    cv.add_argument("--receipt", type=Path, help="write reproducibility JSON here (default: stderr)")
    for p in (obs, df, cv):
        p.add_argument("--sources", type=Path, default=Path(__file__).resolve().parent / "data" / "SOURCES.json",
                       help="SHA-256-keyed source query manifest, useful for CSV")
        p.add_argument("--zone", required=True, help="IANA timezone, e.g. America/New_York")
        p.add_argument("--start", type=instant, required=p is cv, help="inclusive offset-bearing timestamp")
        p.add_argument("--end", type=instant, required=p is cv, help="exclusive offset-bearing timestamp")
        p.add_argument("snapshot", type=Path, metavar="before" if p is df else "snapshot")
    df.add_argument("after", type=Path)
    args = parser.parse_args()
    if (args.start is None) != (args.end is None) or (args.start and args.start >= args.end):
        parser.error("supply both --start and --end with start < end")
    try:
        zone = ZoneInfo(args.zone)
        data = load_snapshot(args.snapshot, args.sources)
        if args.command == "ledger":
            rows = (o.ledger(zone) for _, o in sorted(data.rows.items())
                    if (args.approval is None or o.approval == args.approval)
                    and set(args.qualifier) <= set(o.tags)
                    and (args.start is None or args.start <= o.utc < args.end))
            table(LEDGER, rows)
        elif args.command == "diff":
            difference(data, load_snapshot(args.after, args.sources), args, zone)
        else:
            if not (0 < args.minutes <= 1440 and 0 <= args.phase_minutes < args.minutes):
                raise ValueError("require 1 <= cadence minutes <= 1440 and 0 <= phase < cadence")
            if args.anchor is not None and args.phase_minutes:
                raise ValueError("choose an absolute anchor or a local midnight phase")
            if not data.rows and not args.expect_series:
                raise ValueError("empty snapshot; supply --expect-series with the four source identifiers")
            deliver_coverage(data, args, zone)
    except (OSError, ValueError, ZoneInfoNotFoundError, csv.Error, OverflowError) as err:
        parser.exit(2, f"gage: {err}\n")


if __name__ == "__main__":
    cli()
