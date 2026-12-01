"""Reprice imported interval energy against a recurring civil-time tariff."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SECOND = timedelta(seconds=1)
FIELDS = {"interval_start", "interval_end", "consumption"}
DECIMAL = re.compile(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?")
CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")


def number(value, label):
    if not isinstance(value, str) or not DECIMAL.fullmatch(value):
        raise ValueError(f"{label} must be a decimal string (18 integral, 12 decimal digits max)")
    return Fraction(value)


def instant(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("expected a whole-second ISO timestamp with an explicit UTC offset")
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


@dataclass(frozen=True)
class Schedule:
    starts: tuple
    bands: tuple

    def at(self, local):
        return self.bands[bisect_right(self.starts, 60 * local.hour + local.minute) - 1]


@dataclass(frozen=True)
class Tariff:
    name: str
    currency: str
    zone: ZoneInfo
    rates: dict
    days: tuple


def load_tariff(obj):
    fields = {"name", "currency", "zone", "rates", "weekday", "weekend"}
    if not isinstance(obj, dict) or set(obj) != fields:
        raise ValueError("tariff requires exactly: " + ", ".join(sorted(fields)))
    if not isinstance(obj["name"], str) or not obj["name"].strip():
        raise ValueError("tariff name must be nonempty")
    if not isinstance(obj["currency"], str) or not re.fullmatch("[A-Z]{3}", obj["currency"]):
        raise ValueError("currency requires a three-letter uppercase code")
    if not isinstance(obj["zone"], str):
        raise ValueError("zone must be an IANA zone name")
    try:
        zone = ZoneInfo(obj["zone"])
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"unknown IANA zone {obj['zone']!r}, check installed tzdata") from error
    if not isinstance(obj["rates"], dict) or not obj["rates"]:
        raise ValueError("rates must be a nonempty object")
    rates = {key: number(value, f"rate {key!r}") for key, value in obj["rates"].items()}
    if any(not key.strip() for key in rates):
        raise ValueError("rate names must be nonempty")
    days = []
    for day in ("weekday", "weekend"):
        items = obj[day]
        if not isinstance(items, list) or not items:
            raise ValueError(f"{day} needs at least a midnight rate")
        starts, bands = [], []
        for item in items:
            if not isinstance(item, list) or len(item) != 2 or not all(isinstance(x, str) for x in item):
                raise ValueError(f"{day} requires [HH:MM, band] pairs")
            time, band = item
            if not CLOCK.fullmatch(time) or band not in rates:
                raise ValueError(f"invalid time or unknown rate in {day}: {item}")
            boundary = 60 * int(time[:2]) + int(time[3:])
            if (not starts and boundary != 0) or (starts and boundary <= starts[-1]):
                raise ValueError(f"{day} must begin at 00:00 and increase strictly")
            starts.append(boundary)
            bands.append(band)
        days.append(Schedule(tuple(starts), tuple(bands)))
    return Tariff(obj["name"], obj["currency"], zone, rates, tuple(days))


def read_meter(lines):
    reader = csv.DictReader(lines, strict=True)
    if reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS) or set(reader.fieldnames) != FIELDS:
        raise ValueError("CSV needs interval_start,interval_end,consumption columns")
    readings = []
    for row in reader:
        try:
            if None in row:
                raise ValueError("unexpected extra column")
            start, end = instant(row["interval_start"]), instant(row["interval_end"])
            energy = number(row["consumption"], "consumption")
            if start >= end:
                raise ValueError("end must be later than start in UTC")
            if energy < 0:
                raise ValueError("negative consumption")
        except (ValueError, OverflowError) as error:
            raise ValueError(f"CSV line {reader.line_num}: {error}") from error
        readings.append((start, end, reader.line_num, energy))
    readings.sort()
    if not readings:
        raise ValueError("empty meter file")
    for left, right in zip(readings, readings[1:]):
        if left[1] > right[0]:
            raise ValueError(f"overlap at CSV lines {left[2]} and {right[2]}")
    return readings


def clock_state(instant, zone):
    local = instant.astimezone(zone)
    return local.utcoffset(), local.fold


def segments(start, end, tariff):
    """Walk actual time to each local minute and any offset jump inside that minute."""
    cursor = start
    segment_start, previous = start, None
    while cursor < end:
        local = cursor.astimezone(tariff.zone)
        band = tariff.days[int(local.weekday() >= 5)].at(local)
        key = (band, local.date(), local.utcoffset(), local.fold)
        if previous is not None and key != previous:
            yield segment_start, cursor, previous[0]
            segment_start = cursor
        previous = key
        length = min((end - cursor) // SECOND, 60 - local.second)
        boundary = cursor + length * SECOND
        original = (local.utcoffset(), local.fold)
        if clock_state(boundary, tariff.zone) != original:
            # Offset jumps and the end of a historical fold can be subminute.
            lo, hi = 1, length
            while lo < hi:
                mid = (lo + hi) // 2
                if clock_state(cursor + mid * SECOND, tariff.zone) == original:
                    lo = mid + 1
                else:
                    hi = mid
            boundary = cursor + lo * SECOND
        cursor = boundary
    yield segment_start, end, previous[0]


def calculate(tariff, lines):
    readings = read_meter(lines)
    ledger, audit, gaps = [], [], []
    input_kwh = allocated = charge = lower = upper = Fraction()
    elapsed = 0
    previous_end = None
    for start, end, line, energy in readings:
        duration = (end - start) // SECOND
        if previous_end is not None and start > previous_end:
            gaps.append(dict(utc_start=previous_end.isoformat(), utc_end=start.isoformat(),
                             elapsed_seconds=(start - previous_end) // SECOND))
        previous_end = end
        row_sum = row_charge = Fraction()
        active_rates = set()
        for a, b, band in segments(start, end, tariff):
            seconds = (b - a) // SECOND
            share = energy * seconds / duration
            price = share * tariff.rates[band]
            local = a.astimezone(tariff.zone)
            ledger.append(dict(csv_line=line, utc_start=a.isoformat(), utc_end=b.isoformat(),
                               local_start=local.isoformat(), local_end=b.astimezone(tariff.zone).isoformat(),
                               start_fold=local.fold, band=band, elapsed_seconds=seconds,
                               rate_per_kwh=str(tariff.rates[band]), kwh=str(share), charge=str(price)))
            row_sum += share
            row_charge += price
            active_rates.add(tariff.rates[band])
            elapsed += seconds
        if row_sum != energy:
            raise ArithmeticError(f"failed energy reconciliation on CSV line {line}")
        input_kwh += energy
        allocated += row_sum
        floor = energy * min(active_rates)
        ceiling = energy * max(active_rates)
        audit.append(dict(csv_line=line, utc_start=start.isoformat(), utc_end=end.isoformat(),
                          input_kwh=str(energy), allocated_kwh=str(row_sum), modeled_charge=str(row_charge),
                          lower_charge=str(floor), upper_charge=str(ceiling)))
        charge += row_charge
        lower += floor
        upper += ceiling
    return {"schema": 2, "tariff": tariff.name, "zone": str(tariff.zone), "currency": tariff.currency,
            "model": "uniform power within each input interval, energy charges only",
            "totals": dict(readings=len(readings), elapsed_seconds=elapsed, input_kwh=str(input_kwh),
                           allocated_kwh=str(allocated), modeled_charge=str(charge),
                           lower_charge=str(lower), upper_charge=str(upper)),
            "reading_audit": audit, "unmetered_gaps": gaps, "segments": ledger}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tariff", type=Path, help="tariff JSON")
    parser.add_argument("meter", type=Path, help="interval CSV, single import meter")
    parser.add_argument("-o", "--output", type=Path, help="write JSON atomically (default stdout)")
    args = parser.parse_args()
    temp_path = None
    try:
        if args.output and args.output.exists() and any(
            args.output.samefile(source) for source in (args.tariff, args.meter)
        ):
            raise ValueError("output would overwrite an input")
        tariff = load_tariff(json.loads(args.tariff.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs))
        with args.meter.open(encoding="utf-8-sig", newline="") as meter:
            result = calculate(tariff, meter)
        if args.output:
            with NamedTemporaryFile("w", encoding="utf-8", dir=args.output.parent, delete=False) as handle:
                temp_path = Path(handle.name)
                json.dump(result, handle, indent=2)
                handle.write("\n")
            os.replace(temp_path, args.output)
        else:
            print(json.dumps(result, indent=2))
    except (ValueError, OSError, csv.Error, OverflowError) as error:
        parser.exit(2, f"tariff-fold: {error}\n")
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
