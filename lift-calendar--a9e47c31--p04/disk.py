"""Replay a timed physical-track schedule. Python 3.10+ standard library."""
import argparse
import csv
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

POLICIES = ("fcfs", "look", "frozen")


@dataclass(frozen=True)
class Event:
    id: int
    arrival: int
    track: int
    start: int
    finish: int
    distance: int
    wait: int
    batch: int


def simulate(trace, policy, transfer=2):
    """Trace is an iterable of (arrival, track) pairs. IDs follow input order."""
    if policy not in POLICIES or type(transfer) is not int or transfer < 1:
        raise ValueError("choose fcfs/look/frozen and a positive integer transfer")
    future = []
    for index, (arrival, track) in enumerate(trace):
        if type(arrival) is not int or arrival < 0 or type(track) is not int or not 0 <= track <= 63:
            raise ValueError(f"request {index}: need integer arrival >= 0 and track in 0..63")
        future.append((arrival, index, track))
    future.sort()
    head, direction, clock, cursor, batch = 32, 1, 0, 0, 0
    ready, active, events = [], [], []
    while cursor < len(future) or ready or active:
        if not ready and not active:
            clock = max(clock, future[cursor][0])
        while cursor < len(future) and future[cursor][0] <= clock:
            ready.append(future[cursor])
            cursor += 1
        if policy == "frozen":
            if not active:
                active, ready = ready, []
                batch += 1
            pool = active
        else:
            pool = ready
        if policy == "fcfs":
            chosen = pool[0]
        else:
            ahead = [r for r in pool if (r[2] - head) * direction >= 0]
            if not ahead:
                direction *= -1
                ahead = pool
            chosen = min(ahead, key=lambda r: (abs(r[2] - head), r[0], r[1]))
        pool.remove(chosen)
        arrival, index, track = chosen
        distance = abs(head - track)
        finish = clock + distance + transfer
        events.append(Event(index, arrival, track, clock, finish, distance, clock - arrival, batch))
        head, clock = track, finish
    return events


def metrics(events):
    return dict(seek=sum(e.distance for e in events),
                max_wait=max((e.wait for e in events), default=0),
                finish=events[-1].finish if events else 0)


def read_trace(path):
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle, strict=True)
        if next(reader, None) != ["arrival", "track"]:
            raise ValueError("expected header arrival,track")
        rows = []
        for number, row in enumerate(reader, start=2):
            if len(row) != 2:
                raise ValueError(f"row {number}: expected two fields")
            rows.append(tuple(map(int, row)))
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="CSV with header arrival,track")
    parser.add_argument("policy", choices=POLICIES)
    parser.add_argument("--transfer", type=int, default=2)
    args = parser.parse_args()
    try:
        events = simulate(read_trace(args.trace), args.policy, args.transfer)
    except (ValueError, csv.Error, OSError) as exc:
        parser.exit(2, f"invalid trace: {exc}\n")
    writer = csv.DictWriter(sys.stdout, fieldnames=Event.__dataclass_fields__, lineterminator="\n")
    writer.writeheader()
    writer.writerows(asdict(e) for e in events)


if __name__ == "__main__":
    main()
