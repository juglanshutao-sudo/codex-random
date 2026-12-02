"""Recreate two original fictional GTFS submissions deterministically."""
import csv
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent


def table(path, name, fields, rows):
    with (path/(name+".txt")).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(rows)


def run():
    for side in ("before", "after"):
        path = HERE/side
        path.mkdir(exist_ok=True)
        old = side == "before"
        table(path, "agency", "agency_id agency_name agency_url agency_timezone",
              [("F", "Fictional Harbour", "https://example.org/harbour", "Europe/London")])
        table(path, "routes", "route_id agency_id route_short_name route_long_name route_type",
              [(r, "F", r, n, 3) for r, n in [("H", "Harbour"), ("S", "Shuttle")]])
        table(path, "stops", "stop_id stop_name stop_lat stop_lon",
              [("Q", "Quay", 51.50, -0.10), ("W", "Wharf", 51.51, -0.11)])
        table(path, "feed_info", "feed_publisher_name feed_publisher_url feed_lang feed_start_date feed_end_date feed_version",
              [("Fictional Harbour", "https://example.org/harbour", "en", 20261224, 20261226 if old else 20261227, side)])
        table(path, "calendar", "service_id monday tuesday wednesday thursday friday saturday sunday start_date end_date",
              [("DAILY", 1, 1, 1, 1, 1, 1, 1, 20261224, 20261226)])
        overrides = [("XMAS", 20261225, 1), ("FREQ", 20261226, 1)]
        if not old:
            overrides.append(("DAILY", 20261225, 2))
        table(path, "calendar_dates", "service_id date exception_type", overrides)
        trips = [("H", "0", "DAILY", "early_old" if old else "early_new", "07:30:00"),
                 ("H", "0", "XMAS", "night", "25:05:00"),
                 ("H", "1", "XMAS", "inbound", "23:10:00" if old else "23:12:00"),
                 ("S", "0", "FREQ", "loop", "08:00:00")]
        if not old:
            trips.append(("H", "0", "XMAS", "night_extra", "25:05:00"))
        table(path, "trips", "route_id service_id trip_id direction_id",
              [(r, s, trip, d) for r, d, s, trip, t in trips])
        stops = []
        for _, _, _, trip, t in trips:
            h, m, sec = map(int, t.split(":"))
            end = f"{h+(m+8)//60:02}:{(m+8)%60:02}:{sec:02}"
            stops.extend([(trip, end, end, "W", 10), (trip, t, t, "Q", 2)])
        table(path, "stop_times", "trip_id arrival_time departure_time stop_id stop_sequence", stops)
        table(path, "frequencies", "trip_id start_time end_time headway_secs exact_times", [("loop", "08:00:00", "09:00:00", 600, 0)])
    with ZipFile(HERE/"after.zip", "w") as z:
        for p in sorted((HERE/"after").glob("*.txt")):
            z.writestr(ZipInfo(p.name, (2026, 1, 1, 0, 0, 0)), p.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    run()
