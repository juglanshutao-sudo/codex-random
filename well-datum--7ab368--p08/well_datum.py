#!/usr/bin/env python3
"""Replay two approved measuring-point ledgers against manual well measurements."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

READINGS = "observation well point measured reading unit direction release source".split()
LEDGER = "entry well point start end recorded policy datum lsd offset unit source".split()
TIES = "entry well from_datum to_datum start end shift_m source".split()
SIDE = "entry source start end recorded policy datum lsd_m offset_m depth_lsd_m elevation_m".split()
COMPARE = "transform_entry transform_source shift_m old_in_new_datum_m delta_m later_prospective_entry prospective_state status reason".split()
OUTPUT = READINGS + [f"{prefix}_{field}" for prefix in ("old", "new") for field in SIDE] + COMPARE
UNITS = {"m": Decimal(1), "cm": Decimal(".01"), "ft": Decimal(".3048")}
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")
NUMBER = re.compile(r"[+-]?(?:\d{1,12}(?:\.\d{1,9})?|\.\d{1,9})", re.ASCII)


class Issue(ValueError):
    pass


def instant(value):
    if not TIME.fullmatch(value):
        raise Issue("invalid_time")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as error:
        raise Issue("invalid_time") from error


def number(value):
    if not NUMBER.fullmatch(value):
        raise Issue("invalid_number")
    return Decimal(value)


def metres(value, unit):
    if unit not in UNITS:
        raise Issue("unknown_unit")
    return number(value) * UNITS[unit]


def fmt(value):
    if not value:
        return "0"
    output = format(value, "f")
    if "." in output:
        return output.rstrip("0").rstrip(".")
    return output


def load(path, columns, identity, hashes, label):
    data = path.read_bytes()
    hashes[label] = hashlib.sha256(data).hexdigest()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(columns):
        raise Issue(f"{label}: unexpected header, expected {','.join(columns)}")
    rows, seen = [], set()
    for raw in reader:
        if None in raw or None in raw.values():
            raise Issue(f"{label}:{reader.line_num}: wrong cell count")
        row = {key: value.strip() for key, value in raw.items()}
        key = row[identity]
        if not key or key in seen:
            raise Issue(f"{label}:{reader.line_num}: missing or repeated {identity}")
        seen.add(key)
        rows.append(row)
    return rows


class Periods:
    """An invalid date makes selection uncertain for its own key."""
    def __init__(self, rows, keys):
        self.by_key = defaultdict(list)
        self.invalid = defaultdict(list)
        for row in rows:
            key = tuple(row[k] for k in keys)
            if not all(key):
                raise Issue(f"{row['entry']}: missing ledger key")
            try:
                start = instant(row["start"])
                end = instant(row["end"]) if row["end"] else None
                if end and end <= start:
                    raise Issue("invalid_interval")
                self.by_key[key].append((start, end, row))
            except Issue:
                self.invalid[key].append(row["entry"])

    def select(self, key, when, kind):
        if key in self.invalid:
            raise Issue(f"{kind}_invalid_interval=" + "|".join(sorted(self.invalid[key])))
        matches = [row for start, end, row in self.by_key.get(key, ())
                   if start <= when and (end is None or when < end)]
        if len(matches) > 1:
            raise Issue(f"{kind}_overlap=" + "|".join(sorted(row["entry"] for row in matches)))
        if not matches:
            raise Issue(f"{kind}_missing")
        return matches[0]

    def upcoming(self, key, when):
        candidates = [(start, row["entry"]) for start, _, row in self.by_key.get(key, ())
                      if row["policy"] == "prospective" and start > when]
        if not candidates:
            return "", ""
        nearest = min(start for start, _ in candidates)
        entries = sorted(entry for start, entry in candidates if start == nearest)
        return "|".join(entries), "multiple" if len(entries) > 1 else "single"


def calculate(row, distance):
    if not row["source"]:
        raise Issue("missing_source")
    if not row["datum"] or row["datum"].lower() in {"unknown", "unspecified"}:
        raise Issue("unknown_datum")
    if row["policy"] not in {"baseline", "prospective", "correction"}:
        raise Issue("unknown_policy")
    instant(row["recorded"])
    base = metres(row["lsd"], row["unit"])
    offset = metres(row["offset"], row["unit"])
    depth = distance - offset
    return {"lsd_m": fmt(base), "offset_m": fmt(offset), "depth_lsd_m": fmt(depth),
            "elevation_m": fmt(base - depth)}


def replay(obs, old, new, ties):
    out = dict.fromkeys(OUTPUT, "")
    out.update(obs, status="review")
    try:
        if not obs["well"] or not obs["point"]:
            raise Issue("missing_well_or_point")
        when = instant(obs["measured"])
        key = (obs["well"], obs["point"])
        out["later_prospective_entry"], out["prospective_state"] = new.upcoming(key, when)
        if not obs["source"]:
            raise Issue("missing_observation_source")
        if obs["direction"] not in {"up", "down"}:
            raise Issue("unknown_direction")
        distance = metres(obs["reading"], obs["unit"])
        if distance < 0:
            raise Issue("negative_unsigned_reading")
        if obs["direction"] == "up":
            distance = -distance
        reasons = []
        for side, periods in (("old", old), ("new", new)):
            try:
                row = periods.select(key, when, "interval")
                values = {k: row[k] for k in SIDE if k in row}
                out.update({f"{side}_{k}": v for k, v in values.items()})
                converted = calculate(row, distance)
                out.update({f"{side}_{k}": v for k, v in converted.items()})
            except Issue as error:
                reasons.append(f"{side}:{error}")
        if reasons:
            raise Issue("/".join(reasons))
        shift = Decimal(0)
        if out["old_datum"] != out["new_datum"]:
            transform = ties.select((obs["well"], out["old_datum"], out["new_datum"]), when, "datum_tie")
            if not transform["source"]:
                raise Issue("datum_tie_missing_source=" + transform["entry"])
            shift = number(transform["shift_m"])
            out.update(transform_entry=transform["entry"], transform_source=transform["source"])
        comparable = Decimal(out["old_elevation_m"]) + shift
        delta = Decimal(out["new_elevation_m"]) - comparable
        out.update(shift_m=fmt(shift), old_in_new_datum_m=fmt(comparable), delta_m=fmt(delta),
                   status="affected" if delta else "unchanged")
    except Issue as error:
        out["reason"] = str(error)
    return out


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


RELEASE_FIELDS = ["release", "well", "target_datum", "observations", "affected", "unchanged",
                  "review", "with_future_warrants", "max_abs_delta_m", "affected_ids_json", "review_ids_json"]


def release_impact(rows):
    """Partition each reading once, and keep action queues traceable to the audit."""
    groups = defaultdict(list)
    for row in rows:
        groups[(row["release"], row["well"], row["new_datum"])].append(row)
    for (release, well, datum), group in sorted(groups.items()):
        by_status = defaultdict(list)
        for row in group:
            by_status[row["status"]].append(row["observation"])
        deltas = [abs(Decimal(row["delta_m"])) for row in group if row["delta_m"]]
        yield dict(release=release, well=well, target_datum=datum, observations=len(group),
                   affected=len(by_status["affected"]), unchanged=len(by_status["unchanged"]),
                   review=len(by_status["review"]),
                   with_future_warrants=sum(bool(row["later_prospective_entry"]) for row in group),
                   max_abs_delta_m=fmt(max(deltas)) if deltas else "",
                   affected_ids_json=json.dumps(sorted(by_status["affected"]), ensure_ascii=False),
                   review_ids_json=json.dumps(sorted(by_status["review"]), ensure_ascii=False))


def run(args):
    if args.out.exists() or args.out.is_symlink():
        raise Issue("output path already exists")
    hashes = {}
    observations = load(args.readings, READINGS, "observation", hashes, "readings")
    old = Periods(load(args.published, LEDGER, "entry", hashes, "published"), ("well", "point"))
    new = Periods(load(args.revised, LEDGER, "entry", hashes, "revised"), ("well", "point"))
    links = load(args.transforms, TIES, "entry", hashes, "transforms") if args.transforms else []
    ties = Periods(links, ("well", "from_datum", "to_datum"))
    rows = [replay(observation, old, new, ties) for observation in observations]
    counts = Counter(row["status"] for row in rows)
    report = {"schema": 2, "observations": len(rows), "counts": dict(sorted(counts.items())),
              "input_sha256": hashes}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        package = Path(temp) / "report"
        package.mkdir()
        write_csv(package / "audit.csv", OUTPUT, rows)
        for state in ("affected", "review"):
            write_csv(package / f"{state}.csv", OUTPUT, (row for row in rows if row["status"] == state))
        write_csv(package / "prospective.csv", OUTPUT, (row for row in rows if row["later_prospective_entry"]))
        write_csv(package / "releases.csv", RELEASE_FIELDS, release_impact(rows))
        (package / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        package.rename(args.out)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("readings", "published", "revised", "out"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--transforms", type=Path, help="approved site-specific vertical ties")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
