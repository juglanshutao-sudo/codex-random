"""Offline reference: examine each key/window's complete history independently."""
import argparse
import json
from collections import defaultdict
from itertools import groupby

from records import config, read_json, validate


def oracle(records, width, grace):
    config(width, grace)
    # Annotate arrivals with the watermark that preceded them. Watermark
    # positions are retained independently to locate each initial firing.
    marks = []
    groups = defaultdict(list)
    wm = None
    timeline = []
    for position, row in enumerate(records, 1):
        validate(row)
        time = row["time"]
        if row["op"] == "watermark":
            if wm is not None and time < wm:
                raise ValueError("watermark moved backward")
            wm = time
            marks.append((position, wm))
        elif row["op"] == "event":
            start = time - time % width
            groups[(start, row["key"])].append((position, wm, row))
        else:
            raise ValueError("unknown operation")

    for (start, key), arrivals in groups.items():
        end = start + width
        crossing = next((pos for pos, mark in marks if mark >= end), None)
        schedule = []
        for pos, mark, row in arrivals:
            if mark is not None and mark >= end + grace:
                timeline.append(dict(at=pos, kind="late", key=key, start=start, end=end,
                                     watermark=mark, event_time=row["time"], value=row["value"]))
            elif crossing is not None:
                schedule.append((max(crossing, pos), row["value"]))
        count = total = 0
        for rev, (pos, values) in enumerate(groupby(schedule, key=lambda item: item[0]), 1):
            batch = [value for _, value in values]
            count += len(batch)
            total += sum(batch)
            phase = "on_time" if pos == crossing else "late_update"
            timeline.append(dict(at=pos, kind="pane", phase=phase, key=key, start=start,
                                 end=end, revision=rev, count=count, total=total))
    return sorted(timeline, key=lambda r: (r["at"], r["start"], r["key"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=argparse.FileType("rb"))
    parser.add_argument("--width", default=10, type=int)
    parser.add_argument("--grace", default=5, type=int)
    args = parser.parse_args()
    try:
        for output in oracle(map(read_json, args.log), args.width, args.grace):
            print(json.dumps(output, sort_keys=True))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"oracle: {exc}\n")
