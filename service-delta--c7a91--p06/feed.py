"""Read the GTFS fields required for service-day comparison."""
import csv
import hashlib
import io
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile
from core import WEEK, calendar_decision, parse_date, seconds


class Tables:
    def __init__(self, path, stack):
        self.path = Path(path)
        self.zip = None if self.path.is_dir() else stack.enter_context(ZipFile(self.path))
        self.hashes = {}
        if self.zip:
            names = self.zip.namelist()
            if len(names) != len(set(names)):
                raise ValueError("duplicate ZIP member names")
            self.names = set(names)
            with self.path.open("rb") as source:
                self.archive_hash = hashlib.file_digest(source, "sha256").hexdigest()
        else:
            self.names = {p.name for p in self.path.iterdir() if p.is_file()}
            self.archive_hash = None

    def rows(self, name, required, optional=False):
        if name not in self.names:
            if optional:
                return
            raise ValueError(f"missing {name} at feed root")
        open_file = self.zip.open if self.zip else lambda n: (self.path / n).open("rb")
        with open_file(name) as source:
            self.hashes[name] = hashlib.file_digest(source, "sha256").hexdigest()
        with open_file(name) as source, io.TextIOWrapper(source, encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            fields = reader.fieldnames or []
            missing = set(required) - set(fields)
            if missing or len(fields) != len(set(fields)):
                raise ValueError(f"{name}: missing {sorted(missing)} or duplicate columns")
            while True:
                start = reader.line_num + 1
                try:
                    row = next(reader)
                except StopIteration:
                    return
                except (csv.Error, UnicodeError) as err:
                    raise ValueError(f"{name}:{start}: {err}") from err
                if None in row or None in row.values():
                    raise ValueError(f"{name}:{start}: wrong number of cells")
                yield reader.line_num, row  # physical ending line for multiline CSV records


@dataclass
class Trip:
    route: str
    direction: str
    service: str
    line: int
    first_sequence: int | None = None
    departure: int | None = None
    stop_line: int | None = None
    first_stop: str = ""
    reason: str = ""
    reason_line: int | None = None


class Feed:
    def __init__(self, path):
        self.rules, self.exceptions, self.trips = {}, {}, {}
        self.by_service = defaultdict(list)
        self.timezones = set()
        self.publisher = self.version = ""
        with ExitStack() as stack:
            tables = Tables(path, stack)
            self.load_calendar(tables)
            self.load_trips(tables)
            for line, row in tables.rows("agency.txt", ["agency_timezone"], optional=True):
                tz = row["agency_timezone"]
                if not tz:
                    raise ValueError(f"agency.txt:{line}: missing agency_timezone")
                self.timezones.add(tz)
            if len(self.timezones) > 1:
                raise ValueError("agency.txt: agency_timezone must agree within one feed")
            self.meta = {"name": Path(path).name, "publisher": self.publisher, "version": self.version,
                         "timezones": sorted(self.timezones), "coverage_basis": self.coverage_basis,
                         "first_day": self.start.isoformat(), "last_day": self.end.isoformat(),
                         "zip_sha256": tables.archive_hash, "tables_sha256": tables.hashes,
                         "trip_count": len(self.trips)}

    def load_calendar(self, tables):
        bounds = []
        for line, row in tables.rows("calendar.txt", ["service_id", *WEEK, "start_date", "end_date"], True):
            service = row["service_id"]
            mask = tuple(row[day] for day in WEEK)
            start, end = parse_date(row["start_date"]), parse_date(row["end_date"])
            if not service or service in self.rules or set(mask) - {"0", "1"} or end < start:
                raise ValueError(f"calendar.txt:{line}: invalid or duplicate rule")
            self.rules[service] = start, end, mask, line
            bounds.extend((start, end))
        for line, row in tables.rows("calendar_dates.txt", ["service_id", "date", "exception_type"], True):
            key = row["service_id"], parse_date(row["date"])
            kind = row["exception_type"]
            if not key[0] or key in self.exceptions or kind not in ("1", "2"):
                raise ValueError(f"calendar_dates.txt:{line}: invalid or duplicate exception")
            self.exceptions[key] = kind, line
            bounds.append(key[1])
        if not bounds:
            raise ValueError("no calendar rules or dated exceptions")
        self.start, self.end = min(bounds), max(bounds)
        self.coverage_basis = "calendar envelope (inferred)"
        for line, row in tables.rows("feed_info.txt", [], True):
            if line != 2:
                raise ValueError("feed_info.txt: expected one row")
            self.publisher, self.version = row.get("feed_publisher_name", ""), row.get("feed_version", "")
            start, end = row.get("feed_start_date", ""), row.get("feed_end_date", "")
            if bool(start) != bool(end):
                raise ValueError("feed_info.txt: incomplete publication bounds")
            if start:
                self.start, self.end = parse_date(start), parse_date(end)
                if self.end < self.start:
                    raise ValueError("feed_info.txt: reversed publication bounds")
                self.coverage_basis = "feed_info.txt"

    def load_trips(self, tables):
        services = self.rules.keys() | {key[0] for key in self.exceptions}
        for line, row in tables.rows("trips.txt", ["route_id", "service_id", "trip_id"]):
            trip, route, service = row["trip_id"], row["route_id"], row["service_id"]
            direction = row.get("direction_id", "")
            if not trip or trip in self.trips or not route or service not in services or direction not in ("", "0", "1"):
                raise ValueError(f"trips.txt:{line}: invalid ID, direction, service reference or duplicate trip {trip!r}")
            self.trips[trip] = Trip(route, direction, service, line)
            self.by_service[service].append(trip)
        seen_sequences = defaultdict(set)
        for line, row in tables.rows("stop_times.txt", ["trip_id", "stop_sequence"]):
            trip = self.trips.get(row["trip_id"])
            seq = row["stop_sequence"]
            if trip is None or not seq.isascii() or not seq.isdigit():
                raise ValueError(f"stop_times.txt:{line}: unknown trip or invalid stop_sequence")
            seq = int(seq)
            seen = seen_sequences[row["trip_id"]]
            if seq in seen:
                raise ValueError(f"stop_times.txt:{line}: duplicate stop_sequence {seq} for {row['trip_id']!r}")
            seen.add(seq)
            if row.get("start_pickup_drop_off_window") or row.get("end_pickup_drop_off_window"):
                trip.reason, trip.reason_line = "booking_window (stop_times.txt)", line
            if trip.first_sequence is not None and seq > trip.first_sequence:
                continue
            trip.first_sequence, trip.stop_line = seq, line
            trip.first_stop = row.get("stop_id", "")
            raw = row.get("departure_time", "")
            try:
                trip.departure = seconds(raw) if raw else None
            except ValueError as err:
                raise ValueError(f"stop_times.txt:{line}: {err}") from err
        for line, row in tables.rows("frequencies.txt", ["trip_id"], True):
            trip = self.trips.get(row["trip_id"])
            if trip is None:
                raise ValueError(f"frequencies.txt:{line}: unknown trip")
            trip.reason, trip.reason_line = "frequency_template (frequencies.txt)", line
        for trip in self.trips.values():
            if not trip.reason and trip.departure is None:
                trip.reason = "missing stop_times" if trip.stop_line is None else "missing first departure (stop_times.txt)"
                trip.reason_line = trip.stop_line

    def decision(self, service, day):
        return calendar_decision(day, self.rules.get(service), self.exceptions.get((service, day)))

    def groups(self, day):
        groups = defaultdict(list)
        for service, trip_ids in self.by_service.items():
            if self.decision(service, day)[0]:
                for trip_id in trip_ids:
                    trip = self.trips[trip_id]
                    groups[(trip.route, trip.direction)].append(trip_id)
        return groups
