"""Repeat the pre-specified six-week observational check on the NAB NYC taxi series."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path

from experiment import counter, report, trial

DIGEST = "d8fa6f7f0734bf5c8be12c52a94e20a82664c397d9dec4449156bd453d32856d"
START = datetime(2014, 7, 1)
END = START + timedelta(weeks=6)


def evaluate(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("NAB input digest differs from the registered source")
    half_hours = []
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        timestamp = datetime.fromisoformat(row["timestamp"])
        if START <= timestamp < END:
            if timestamp != START + timedelta(minutes=30*len(half_hours)):
                raise ValueError("non-contiguous half-hour in evaluation window")
            half_hours.append(int(row["value"]))
    if len(half_hours) != 42*48:
        raise ValueError("incomplete observational window")
    hourly = [a+b for a,b in zip(half_hours[::2], half_hours[1::2], strict=True)]
    first_utc = START.replace(tzinfo=timezone(timedelta(hours=-4))).astimezone(timezone.utc)
    split = 28*24
    history = counter(hourly[:split], first_utc)
    runs = [{"mask_seed": seed, **trial(history, hourly[split:], seed, None)}
            for seed in range(1000, 1012)]
    return {"dataset_sha256": DIGEST, "local_window": [START.date().isoformat(), END.date().isoformat()],
            "calibration_hours": split, "held_out_hours": len(hourly) - split,
            "capacity": None, **report(runs)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(args.source), indent=2))
    except (OSError, ValueError) as err:
        parser.exit(2, f"{err}\n")
