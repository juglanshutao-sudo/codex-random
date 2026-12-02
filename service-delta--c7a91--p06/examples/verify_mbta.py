"""Audit two pinned MBTA archives (local paths), without shipping the operator's feeds."""
import argparse
import csv
from collections import Counter
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from feed import Feed
from service_delta import compare

ARCHIVES = [
    ("20261118", "7095f6d0277af88acff3b08049d25f3e9f0829a057f654e5d41798eb4fa217bc"),
    ("20261120", "10b653ec53ade63049ec8606451edc4a864c2216a8e3f76fc5c59d907909faf2")
]


def raw_rows(z, name):
    with z.open(name+".txt") as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)


def alternate_count(path):
    """Independent direct count for Wednesday, 25 Nov; separate parser and no project calendar helpers."""
    with ZipFile(path) as archive:
        services = {r["service_id"] for r in raw_rows(archive,"calendar") if r["wednesday"] == "1"
                    and r["start_date"] <= "20261125" <= r["end_date"]}
        additions, removals = [], []
        for r in raw_rows(archive,"calendar_dates"):
            if r["date"] == "20261125":
                (additions if r["exception_type"] == "1" else removals).append(r["service_id"])
        services = (services | set(additions)) - set(removals)
        trips = {r["trip_id"]: (r["route_id"],r.get("direction_id","")) for r in raw_rows(archive,"trips")
                 if r["service_id"] in services}
        first = {}
        for r in raw_rows(archive,"stop_times"):
            tid = r["trip_id"]
            if tid in trips:
                seq = int(r["stop_sequence"])
                if tid not in first or first[tid][0] > seq:
                    first[tid] = (seq, r["departure_time"])
    assert trips.keys() == first.keys()
    overnight = [t for _, t in first.values() if int(t.split(":")[0]) >= 24]
    return Counter(trips.values()), dict(service_ids_added=len(additions), service_ids_removed=len(removals),
        first_departures_after_midnight=len(overnight), latest_first_departure=max(overnight))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("older", type=Path)
    ap.add_argument("newer", type=Path)
    args = ap.parse_args()
    provenance = []
    for p, (key, expected) in zip((args.older, args.newer), ARCHIVES):
        with p.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()
        if actual != expected:
            raise SystemExit(f"unexpected SHA-256 for {p}: {actual}")
        with ZipFile(p) as z:
            info = next(raw_rows(z, "feed_info"))
        provenance.append(dict(url=f"https://cdn.mbtace.com/archive/{key}.zip", sha256=actual,
                               bytes=p.stat().st_size, feed_version=info["feed_version"],
                               publication=[info["feed_start_date"], info["feed_end_date"]]))
    old, new = Feed(args.older), Feed(args.newer)
    boundary = compare(old, new, date(2026,11,19), date(2026,11,20))
    assert [r["status"] for r in boundary["coverage"]] == ["before_only", "after_only"]
    assert not boundary["changes"] and not boundary["fully_comparable"]
    same = compare(new, new, date(2026,11,25), date(2026,11,25))
    counts, metrics = alternate_count(args.newer)
    observed = {(r["route"], r["direction"]): r["matched"] for r in same["summary"]}
    assert same["fully_comparable"] and not same["changes"]
    assert observed == dict(counts)
    print(json.dumps(dict(index_url="https://cdn.mbta.com/archive/archived_feeds.txt", archives=provenance,
        cross_release_coverage=boundary["coverage"], same_release_check_date="2026-11-25",
        independent_group_counts_equal=True, groups=len(counts), matched_departures=sum(counts.values()),
        route_1_outbound=counts[("1","0")], **metrics), indent=2))


if __name__ == "__main__":
    main()
