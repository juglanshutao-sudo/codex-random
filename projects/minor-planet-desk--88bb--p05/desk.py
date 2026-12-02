#!/usr/bin/env python3
"""Review fixed-site optical MPC1992 observations and export traceable tracklets."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile

D = Decimal
HEADERS = set("COD CON OBS MEA TEL NET BND COM ACK AC2 NUM START END".split())
OPTICAL = set(" CPBceAMNnDZ")
OBS_FIELDS = "line target number designation station discovery note technique utc ra_deg dec_deg magnitude band catalog reference track raw".split()
TRACK_FIELDS = "track target station records epochs duplicate_positions conflict_epochs first_utc last_utc span_seconds path_arcsec mean_rate_arcsec_hour quality".split()
INTERVAL_FIELDS = "track start_lines end_lines start_utc end_utc elapsed_seconds separation_arcsec rate_arcsec_hour quality".split()
REJECT_FIELDS = "line reason text raw_hex".split()


def read_time(field):
    m = re.fullmatch(r"(\d{4}) (\d{2}) (\d{2})(?:\.(\d{1,6}))? *", field)
    if not m:
        raise ValueError("columns 16–32: expected YYYY MM DD.dddddd")
    year, month, day = map(int, m.groups()[:3])
    try:
        midnight = datetime(year, month, day, tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(f"columns 16–32: {exc}") from exc
    fraction = D("0." + (m[4] or "0"))
    return midnight + timedelta(microseconds=int(fraction * 86400000000))


def angle(field, ra):
    label = "columns 33–44" if ra else "columns 45–56"
    sign = 1
    if not ra:
        if field[0] not in "+-":
            raise ValueError(f"{label}: missing declination sign")
        sign = -1 if field[0] == "-" else 1
        field = field[1:]
    match = re.fullmatch(r"(\d{2}) (\d{2}) (\d{2}(?:\.\d+)?) *", field)
    if not match:
        raise ValueError(f"{label}: expected sexagesimal hours/degrees, minutes and seconds")
    major, minute, second = map(D, match.groups())
    limit = 24 if ra else 90
    if minute >= 60 or second >= 60 or major > limit or (major == limit and (ra or minute or second)):
        raise ValueError(f"{label}: coordinate outside its range")
    result = (major + minute / 60 + second / 3600) * (15 if ra else 1)
    return result.copy_negate() if sign < 0 else result


def stamp(dt):
    return dt.isoformat(timespec="microseconds").replace("+00:00", "Z")


@dataclass
class Point:
    row: dict
    time: datetime
    ra: Decimal
    dec: Decimal


def parse(raw, line):
    if len(raw) != 80:
        raise ValueError(f"record width {len(raw)} bytes, expected 80")
    if any(b < 32 or b > 126 for b in raw):
        raise ValueError("record contains a non-printable or non-ASCII byte")
    s = raw.decode("ascii")
    number, design = s[:5].strip(), s[5:12].strip()
    if not (number or design):
        raise ValueError("columns 1–12: missing object identifier")
    if s[12] not in " *":
        raise ValueError("column 13: expected blank or discovery asterisk")
    if s[14] not in OPTICAL:
        raise ValueError(f"column 15: unsupported observation type {s[14]!r}")
    if s[56:65].strip():
        raise ValueError("columns 57–65: expected blanks")
    station = s[77:80]
    if not re.fullmatch(r"[A-Za-z0-9]{3}", station):
        raise ValueError("columns 78–80: expected three-character station")
    dt = read_time(s[15:32])
    ra, dec = angle(s[32:44], True), angle(s[44:56], False)
    mag = s[65:70].strip()
    if mag and not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", mag):
        raise ValueError("columns 66–70: invalid magnitude")
    row = dict(line=line, target=number or design, number=number, designation=design,
               station=station, discovery=s[12].strip(), note=s[13].strip(), technique=s[14].strip(),
               utc=stamp(dt), ra_deg=f"{ra:.10f}", dec_deg=f"{dec:.10f}", magnitude=mag,
               band=s[70].strip(), catalog=s[71].strip(), reference=s[72:77].strip(), raw=s)
    return Point(row, dt, ra, dec)


def arcseconds(a, b):
    """Great-circle separation via atan2, stable for small angles and antipodes."""
    lat1, lat2, dlon = map(math.radians, (a.dec, b.dec, b.ra-a.ra))
    east = math.cos(lat2) * math.sin(dlon)
    north = math.cos(lat1)*math.sin(lat2) - math.sin(lat1)*math.cos(lat2)*math.cos(dlon)
    dot = math.sin(lat1)*math.sin(lat2) + math.cos(lat1)*math.cos(lat2)*math.cos(dlon)
    return math.degrees(math.atan2(math.hypot(east, north), dot)) * 3600


def summarize(points, key):
    epochs = defaultdict(list)
    for p in points:
        p.row["track"] = key
        epochs[p.time].append(p)
    grouped_epochs = []
    duplicates = conflicts = 0
    for group in epochs.values():
        # Every longitude denotes the same direction at either celestial pole.
        unique = {(0 if abs(p.dec) == 90 else p.ra, p.dec) for p in group}
        ambiguous = len(unique) > 1
        duplicates += len(group) - len(unique)
        conflicts += ambiguous
        grouped_epochs.append((group, ambiguous))

    intervals = []
    travel = 0.0
    for (left, left_conflict), (right, right_conflict) in zip(grouped_epochs, grouped_epochs[1:]):
        start, end = left[0], right[0]
        duration = (end.time - start.time).total_seconds()
        quality = "conflicting_endpoint" if left_conflict or right_conflict else "ok"
        distance = rate = ""
        if quality == "ok":
            separation = arcseconds(start, end)
            travel += separation
            distance = f"{separation:.6f}"
            rate = f"{separation * 3600 / duration:.6f}"
        intervals.append(dict(track=key, start_lines=" ".join(str(p.row["line"]) for p in left),
                              end_lines=" ".join(str(p.row["line"]) for p in right),
                              start_utc=stamp(start.time), end_utc=stamp(end.time),
                              elapsed_seconds=f"{duration:.6f}", separation_arcsec=distance,
                              rate_arcsec_hour=rate, quality=quality))

    span = (points[-1].time - points[0].time).total_seconds()
    distance = rate = ""
    flags = []
    if len(epochs) == 1:
        flags.append("single_epoch")
    if duplicates:
        flags.append("duplicate_position")
    if conflicts:
        flags.append("conflicting_epoch")
    elif span:
        distance, rate = f"{travel:.6f}", f"{travel * 3600 / span:.6f}"
    return dict(track=key, target=points[0].row["target"], station=points[0].row["station"],
                records=len(points), epochs=len(epochs), duplicate_positions=duplicates,
                conflict_epochs=conflicts, first_utc=stamp(points[0].time), last_utc=stamp(points[-1].time),
                span_seconds=f"{span:.6f}", path_arcsec=distance, mean_rate_arcsec_hour=rate,
                quality="|".join(flags) or "ok"), intervals


def make_tracks(points, gap):
    grouped = defaultdict(list)
    for p in points:
        grouped[(p.row["target"], p.row["station"])].append(p)
    summaries = []
    for group in sorted(grouped):
        ordered = sorted(grouped[group], key=lambda p: (p.time, p.row["line"]))
        chunk = []
        for p in ordered:
            if chunk and (p.time - chunk[-1].time) > gap:
                summaries.append(summarize(chunk, f"T{len(summaries)+1:04d}"))
                chunk = []
            chunk.append(p)
        summaries.append(summarize(chunk, f"T{len(summaries)+1:04d}"))
    return [row for row, _ in summaries], [item for _, group in summaries for item in group]


def write_csv(dest, fields, rows):
    with dest.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(source, destination, gap_hours):
    if destination.exists():
        raise ValueError("choose a new report directory; destination already exists")
    gap = timedelta(hours=gap_hours)
    points, rejections, headers = [], [], []
    digest = hashlib.sha256()
    blank_lines = lines = 0
    with source.open("rb") as stream:
        for lines, raw_line in enumerate(stream, 1):
            digest.update(raw_line)
            raw = raw_line.removesuffix(b"\n").removesuffix(b"\r")
            if not raw:
                blank_lines += 1
                continue
            token = raw.partition(b" ")[0].decode("ascii", "replace")
            if token in HEADERS and raw.startswith(token.encode() + b" "):
                headers.append(dict(line=lines, text=raw.decode("ascii", "backslashreplace")))
                continue
            try:
                points.append(parse(raw, lines))
            except ValueError as exc:
                rejections.append(dict(line=lines, reason=str(exc), text=raw.decode("ascii","backslashreplace"),
                                       raw_hex=raw.hex()))
    tracks, intervals = make_tracks(points, gap)
    manifest = dict(source=str(source), sha256=digest.hexdigest(), lines=lines, empty_lines=blank_lines,
                    headers=headers, accepted=len(points), rejected=len(rejections), tracks=len(tracks), intervals=len(intervals),
                    stations=dict(sorted(Counter(p.row["station"] for p in points).items())), gap_hours=gap_hours)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "report"
        stage.mkdir()
        write_csv(stage/"observations.csv", OBS_FIELDS, (p.row for p in points))
        write_csv(stage/"tracks.csv", TRACK_FIELDS, tracks)
        write_csv(stage/"intervals.csv", INTERVAL_FIELDS, intervals)
        write_csv(stage/"rejected.csv", REJECT_FIELDS, rejections)
        (stage/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
        stage.rename(destination)
    return manifest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="one ASCII MPC80 observation batch")
    cli.add_argument("out", type=Path, help="new directory for CSV files and manifest")
    cli.add_argument("--gap-hours", type=float, default=8, help="start a new track after a longer gap (default 8)")
    args = cli.parse_args()
    if not (math.isfinite(args.gap_hours) and 0 < args.gap_hours <= 24 * 365000):
        cli.error("gap-hours must be positive and at most 365000 days")
    try:
        result = report(args.source, args.out, args.gap_hours)
    except (OSError, ValueError) as exc:
        cli.exit(2, f"desk: {exc}\n")
    print(f"{result['accepted']} accepted, {result['rejected']} rejected, {result['tracks']} tracks → {args.out}")
    return 1 if result["rejected"] or not result["accepted"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
