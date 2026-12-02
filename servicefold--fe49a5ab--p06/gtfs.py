"""Read the four GTFS geometry tables for a selected trip."""
import csv
from contextlib import ExitStack
from io import TextIOWrapper
from math import isfinite
from pathlib import Path
from zipfile import ZipFile


class Feed(ExitStack):
    def __init__(self, path):
        super().__init__()
        self.path = Path(path)
        self.zip = None
        if not self.path.is_dir():
            self.zip = self.enter_context(ZipFile(self.path))

    def rows(self, table, columns):
        name = table + ".txt"
        if self.zip:
            if self.zip.namelist().count(name) != 1:
                raise ValueError(f"expected one {name} at ZIP root")
            stream = self.zip.open(name)
        else:
            stream = (self.path / name).open("rb")
        with stream, TextIOWrapper(stream, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, restval="", strict=True)
            header = reader.fieldnames or []
            if len(set(header)) != len(header):
                raise ValueError(f"{name}: repeated column")
            for key in columns.split():
                if key not in header:
                    raise ValueError(f"{name}: missing column {key}")
            for row in reader:
                if None in row:
                    raise ValueError(f"{name}:{reader.line_num}: extra CSV fields")
                yield row

    def trips(self):
        return self.rows("trips", "trip_id shape_id")

    def trip(self, trip_id):
        records = [r for r in self.trips() if r["trip_id"] == trip_id]
        if len(records) != 1:
            raise ValueError(f"expected one matching trip, found {len(records)}: {trip_id}")
        shape_id = records[0]["shape_id"]
        if not shape_id:
            raise ValueError(f"trip {trip_id} has no shape_id")
        calls = sequence([r for r in self.rows("stop_times", "trip_id stop_sequence stop_id")
                          if r["trip_id"] == trip_id], "stop_sequence")
        if len(calls) < 2:
            raise ValueError("trip needs at least two stop visits")
        ids = {r["stop_id"] for r in calls}
        stops = {}
        for row in self.rows("stops", "stop_id stop_lat stop_lon"):
            sid = row["stop_id"]
            if sid in ids:
                if sid in stops:
                    raise ValueError(f"duplicate stop_id: {sid}")
                stops[sid] = row
        for r in calls:
            sid = r["stop_id"]
            if sid not in stops:
                raise ValueError(f"unknown stop_id: {sid}")
            r["coords"] = coord(stops[sid], "stop", sid)
            r["name"] = stops[sid].get("stop_name", "")
        shape = sequence([r for r in self.rows("shapes", "shape_id shape_pt_sequence shape_pt_lat shape_pt_lon")
                          if r["shape_id"] == shape_id], "shape_pt_sequence")
        for r in shape:
            r["coords"] = coord(r, "shape_pt", shape_id)
        return shape_id, calls, shape


def sequence(rows, field):
    for r in rows:
        s = r[field]
        if not s.isascii() or not s.isdecimal():
            raise ValueError(f"invalid {field}: {s!r}")
        r[field] = int(s)
    rows.sort(key=lambda r: r[field])
    if any(a[field] == b[field] for a, b in zip(rows, rows[1:])):
        raise ValueError(f"duplicate {field}")
    return rows


def coord(row, prefix, key):
    try:
        lat, lon = float(row[prefix + "_lat"]), float(row[prefix + "_lon"])
        if not (isfinite(lat) and isfinite(lon) and abs(lat) <= 90 and abs(lon) <= 180):
            raise ValueError
        return lat, lon
    except ValueError:
        raise ValueError(f"invalid WGS84 coordinates for {prefix} {key}") from None
