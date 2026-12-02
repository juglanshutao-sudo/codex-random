"""Synthetic six-week choir workload. Optionally compare a frozen V1 choir.py."""
import argparse
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
FIRST = datetime(2026, 10, 5, 4, tzinfo=timezone.utc)
ZONES = list(map(ZoneInfo, ("Asia/Kathmandu", "America/New_York", "Europe/London", "Australia/Lord_Howe")))
MEMBERS = 96
DAYS = 42
QUORUM = 60
CELLS = 36
STEP = timedelta(minutes=5)


def fixture():
    """Build the minute-cell oracle in UTC before localizing the independent input."""
    slots = []
    occupancy = []
    for day in range(DAYS):
        base = FIRST + timedelta(days=day)
        cells = [set() for _ in range(CELLS)]
        for i in range(MEMBERS):
            if (i + day) % 11 == 0:
                continue
            name = f"Member {i:03}"
            zone = ZONES[i % len(ZONES)]
            first = (i * 7 + day * 3) % 12
            stop = first + 12 + ((i * 5 + day) % 12)
            for cell in cells[first:stop]:
                cell.add(name)
            span = [(first, stop)] if i % 5 else [(first, first + 7), (first + 6, stop)]
            for left, right in span:
                row = {"person": name, "zone": str(zone)}
                for key, offset in (("start", left), ("end", right)):
                    local = (base + STEP * offset).astimezone(zone)
                    row[key] = local.isoformat(timespec="minutes")[:16]
                    row[key + "_fold"] = local.fold
                slots.append(row)
        occupancy.append(cells)
    return {"availability": slots, "display_zone": "UTC", "min_minutes": 45, "quorum": QUORUM}, occupancy


def expected(occupancy):
    relay, fixed = [], []
    for day, cells in enumerate(occupancy):
        base = FIRST + timedelta(days=day)
        for same, result in ((True, fixed), (False, relay)):
            candidates = {}
            for left in range(CELLS):
                common = cells[left].copy()
                for right in range(left + 1, CELLS + 1):
                    common &= cells[right - 1]
                    if len(common if same else cells[right - 1]) < QUORUM:
                        break
                    if right - left >= 9:
                        candidates[left, right] = sorted(common)
            for (left, right), names in candidates.items():
                if (left - 1, right) in candidates or (left, right + 1) in candidates:
                    continue
                start, end = base + STEP * left, base + STEP * right
                row = dict(start=start.isoformat(), end=end.isoformat(), seconds=(right-left)*300)
                if same:
                    row["members"] = names
                result.append(row)
    return {"fixed_windows": fixed, "quorum_windows": relay}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="path to frozen V1 choir.py")
    parser.add_argument("--emit-schedule", type=Path, help="also save generated schedule")
    args = parser.parse_args()
    data, cells = fixture()
    if args.emit_schedule:
        args.emit_schedule.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    oracle = expected(cells)
    variants = [("current_full", ROOT / "choir.py", []), ("current_short", ROOT / "choir.py", ["--windows-only"])]
    if args.baseline:
        variants.insert(0, ("v1_full", args.baseline, []))
    results = {}
    full = None
    with tempfile.TemporaryDirectory() as temp:
        source, output = Path(temp) / "input.json", Path(temp) / "output.json"
        source.write_text(json.dumps(data))
        for label, script, flags in variants:
            times = []
            for _ in range(3):
                start = perf_counter()
                subprocess.run([sys.executable, "-B", script, source, "--format", "json", "-o", output, *flags], check=True)
                times.append(round(perf_counter() - start, 4))
            report = json.loads(output.read_bytes())
            assert all(report[k] == v for k, v in oracle.items()), label
            if "segments" in report:
                if full is not None:
                    assert report == full
                full = report
            else:
                assert report == {k: v for k, v in full.items() if k != "segments"}
            results[label] = dict(seconds=times, median=statistics.median(times),
                                  bytes=output.stat().st_size, segments=len(report.get("segments", [])))
    print(json.dumps(dict(python=platform.python_version(), days=DAYS, members=MEMBERS, zones=len(ZONES),
                          records=len(data["availability"]), oracle_counts={k:len(v) for k,v in oracle.items()},
                          oracle_sha256=hashlib.sha256(json.dumps(oracle, sort_keys=True).encode()).hexdigest(),
                          variants=results), indent=2))


if __name__ == "__main__":
    main()
