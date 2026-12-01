"""Audit scheduled GTFS connections between two specified boarding platforms."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from contextlib import ExitStack
import csv
from datetime import date, datetime, timedelta, timezone
import io
import json
from pathlib import Path
import re
import sys
import zipfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

WEEK = "monday tuesday wednesday thursday friday saturday sunday".split()
KEYS = ("from_trip_id", "to_trip_id", "from_route_id", "to_route_id")
TABLES = {
    "agency": "agency_timezone", "stops": "stop_id stop_name", "trips": "trip_id route_id service_id",
    "stop_times": "trip_id stop_sequence stop_id arrival_time departure_time",
    "calendar": "service_id start_date end_date " + " ".join(WEEK),
    "calendar_dates": "service_id date exception_type", "frequencies": "trip_id",
    "transfers": "transfer_type",
}
OPTIONAL = {"calendar", "calendar_dates", "frequencies", "transfers"}
FIELDS = ("arr_date arr_time arr_trip arr_route arr_service arr_seq dep_date dep_time dep_trip "
          "dep_route dep_service dep_seq wait_s minimum_s slack_s rule status").split()


def seconds(s):
    if not re.fullmatch(r"[0-9]{1,2}:[0-5][0-9]:[0-5][0-9]", s):
        raise ValueError(f"invalid service clock {s!r}, expected H:MM:SS or HH:MM:SS")
    h, m, sec = map(int, s.split(":"))
    return h * 3600 + m * 60 + sec


def table(stack, feed, archive, name):
    filename = name + ".txt"
    try:
        binary = archive.open(filename) if archive else (feed / filename).open("rb")
    except (FileNotFoundError, KeyError):
        if name in OPTIONAL:
            return []
        raise ValueError(f"missing {filename}") from None
    reader = csv.DictReader(stack.enter_context(io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")))
    missing = set(TABLES[name].split()) - set(reader.fieldnames or ())
    if missing:
        raise ValueError(f"{filename} missing columns {sorted(missing)}")
    return reader


def calendar(weekly, exceptions):
    if not weekly and not exceptions:
        raise ValueError("need calendar.txt or calendar_dates.txt service records")
    by_day = {}
    for r in exceptions:
        key = (r["date"], r["service_id"])
        if key in by_day or r["exception_type"] not in ("1", "2"):
            raise ValueError(f"ambiguous or invalid calendar_dates entry {key}")
        by_day[key] = r["exception_type"]

    def active(day):
        key = day.strftime("%Y%m%d")
        ids = {r["service_id"] for r in weekly if r["start_date"] <= key <= r["end_date"]
               and r[WEEK[day.weekday()]] == "1"}
        for (d, sid), kind in by_day.items():
            if d == key:
                (ids.add if kind == "1" else ids.discard)(sid)
        return ids
    return active


def specificity(rule):
    f, t, fr, tr = (rule.get(k) for k in KEYS)
    if f and t:
        return 5
    if (f and tr) or (t and fr):
        return 4
    if f or t:
        return 3
    return int(bool(fr)) + int(bool(tr))


def evaluate(rules, arrival, departure, wait, fallback):
    keys = [arrival["trip"], departure["trip"], arrival["route"], departure["route"]]
    matches = [r for r in rules if all(not r.get(k) or r[k] == v for k, v in zip(KEYS, keys))]
    if matches:
        score = max(map(specificity, matches))
        top = [r for r in matches if specificity(r) == score]
        ref = ",".join(str(r["_line"]) for r in top)
        if len(top) > 1:
            return "ambiguous", None, None, "transfers.txt#" + ref
        r = top[0]
        typ = r["transfer_type"] or "0"
        rule = f"transfers.txt#{ref}/type={typ}"
        if typ == "3":
            return "forbidden", None, None, rule
        if typ in ("4", "5"):
            return "review_linked_trips", None, None, rule
        if typ == "1":
            return "timed", None, None, rule
        if typ == "2":
            minimum = int(r["min_transfer_time"])
            if minimum < 0:
                raise ValueError(f"negative minimum at {rule}")
            return ("sufficient" if wait >= minimum else "short"), minimum, wait - minimum, rule
        if typ != "0":
            raise ValueError(f"unknown transfer_type at {rule}")
    else:
        rule = "unlisted"
    if fallback is None:
        return "unknown_minimum", None, None, rule
    return ("sufficient" if wait >= fallback else "short"), fallback, wait - fallback, rule + "/assumed"


def anchor(day, tz):
    # GTFS time zero is twelve elapsed hours before local noon, including on DST dates.
    noon = datetime.combine(day, datetime.min.time().replace(hour=12), tzinfo=tz)
    return int(noon.astimezone(timezone.utc).timestamp()) - 43200


def audit(a):
    start, end = seconds(a.start), seconds(a.end)
    if min(a.window, a.assume_min if a.assume_min is not None else 0) < 0 or end <= start:
        raise ValueError("require end > start and nonnegative window and minimum")
    if a.window > 86400:
        raise ValueError("maximum audit window is 86400 seconds")
    with ExitStack() as stack:
        archive = None if a.feed.is_dir() else stack.enter_context(zipfile.ZipFile(a.feed))
        def read(name):
            return table(stack, a.feed, archive, name)
        zones = {r["agency_timezone"] for r in read("agency")}
        if len(zones) != 1:
            raise ValueError("a single agency_timezone is required")
        tz = ZoneInfo(zones.pop())
        stops = {r["stop_id"]: r for r in read("stops")}
        for sid in (a.from_stop, a.to_stop):
            if sid not in stops or stops[sid].get("location_type") not in (None, "", "0"):
                raise ValueError(f"{sid!r} must identify a stop/platform (location_type 0)")
        active = calendar(list(read("calendar")), list(read("calendar_dates")))
        trips = {r["trip_id"]: r for r in read("trips")}
        frequency = {r["trip_id"] for r in read("frequencies")}
        def ancestors(sid):
            return {sid, stops[sid].get("parent_station") or sid}
        rules = []
        for line, r in enumerate(read("transfers"), 2):
            linked = r["transfer_type"] in ("4", "5")
            if all(r.get(k) in ancestors(sid) or (linked and not r.get(k))
                   for k, sid in [("from_stop_id", a.from_stop), ("to_stop_id", a.to_stop)]):
                rules.append(dict(r, _line=line))
        events = {"arr": [], "dep": []}
        limits = {}
        excluded = Counter()
        for r in read("stop_times"):
            tid, seq = r["trip_id"], int(r["stop_sequence"])
            low, high = limits.get(tid, (seq, seq))
            limits[tid] = min(seq, low), max(seq, high)
            for side, sid, field, access in [
                ("arr", a.from_stop, "arrival_time", "drop_off_type"),
                ("dep", a.to_stop, "departure_time", "pickup_type")]:
                if r["stop_id"] != sid:
                    continue
                trip = trips[tid]
                if r.get(access) not in ("0", "", None) or not r[field] or tid in frequency:
                    why = "frequency" if tid in frequency else ("blank_clock" if not r[field] else access)
                    excluded[side + "_" + why] += 1
                    continue
                events[side].append(dict(trip=tid, seq=seq, sec=seconds(r[field]), time=r[field],
                                         service=trip["service_id"], route=trip["route_id"]))
    arrival_services = active(a.date)
    arrivals = [e for e in events["arr"] if e["service"] in arrival_services
                and start <= e["sec"] < end and e["seq"] > limits[e["trip"]][0]]
    arrivals.sort(key=lambda e: (e["sec"], e["trip"], e["seq"]))
    dep = [e for e in events["dep"] if e["seq"] < limits[e["trip"]][1]]
    base = anchor(a.date, tz)
    timetable = []
    max_days = max((e["sec"] // 86400 for e in dep), default=0)
    for offset in range(start // 86400 - max_days - 2, (end + a.window) // 86400 + 3):
        day = a.date + timedelta(days=offset)
        services, shift = active(day), anchor(day, tz) - base
        timetable.extend((shift + e["sec"], day, e) for e in dep
                         if e["service"] in services and start <= shift + e["sec"] < end + a.window)
    timetable.sort(key=lambda v: (v[0], v[2]["trip"], v[2]["seq"]))
    clocks = [v[0] for v in timetable]
    rows = []
    def leg(prefix, day, event):
        return {prefix + "_" + k: (day.isoformat() if k == "date" else event[k])
                for k in ("date", "time", "trip", "route", "service", "seq")}
    for arr in arrivals:
        origin = leg("arr", a.date, arr)
        before = len(rows)
        for clock, day, event in timetable[bisect_left(clocks, arr["sec"]):bisect_right(clocks, arr["sec"] + a.window)]:
            if (a.date, arr["trip"]) == (day, event["trip"]):
                continue
            wait = clock - arr["sec"]
            status, minimum, slack, rule = evaluate(rules, arr, event, wait, a.assume_min)
            rows.append({**origin, **leg("dep", day, event), "wait_s": wait, "status": status,
                         "rule": rule, "minimum_s": minimum, "slack_s": slack})
        if len(rows) == before:
            rows.append({**origin, "status": "no_departure"})
    return {"date": a.date.isoformat(), "timezone": str(tz), "from": stops[a.from_stop]["stop_name"],
            "to": stops[a.to_stop]["stop_name"], "arrivals": len(arrivals),
            "excluded_stop_time_records_feedwide": dict(excluded),
            "rows": [{k: r.get(k) for k in FIELDS} for r in rows]}


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("feed", type=Path, help="GTFS zip or directory")
    p.add_argument("--date", required=True, type=date.fromisoformat, help="arrival service date YYYY-MM-DD")
    for flag in ("from-stop", "to-stop", "start", "end"):
        p.add_argument("--" + flag, required=True)
    p.add_argument("--window", type=int, default=900, help="inclusive candidate wait in seconds (0–86400)")
    p.add_argument("--assume-min", type=int, help="auditor minimum in seconds for unlisted/type 0")
    p.add_argument("--format", choices=["text", "csv", "json"], default="text")
    a = p.parse_args()
    try:
        result = audit(a)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, csv.Error, ZoneInfoNotFoundError) as e:
        p.exit(2, f"feed/query error: {e}\n")
    if a.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif a.format == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
    else:
        print(f"{result['from']} → {result['to']} | {result['date']} | {result['timezone']} | arrivals={result['arrivals']}")
        print("arrival   route       departure (service date/time)       route       wait_s  min_s slack_s  status / rule")
        for r in result["rows"]:
            disp = {k: "—" if v is None else str(v) for k, v in r.items()}
            print(("{arr_time}  {arr_route:10}  {dep_date:10} {dep_time:8}                "
                   "{dep_route:10}  {wait_s:>5}  {minimum_s:>5} {slack_s:>7}  {status} {rule}").format(**disp))
    if result["excluded_stop_time_records_feedwide"] and a.format != "json":
        print("Excluded records (all service dates at selected platforms):",
              result["excluded_stop_time_records_feedwide"], file=sys.stderr)


if __name__ == "__main__":
    cli()
