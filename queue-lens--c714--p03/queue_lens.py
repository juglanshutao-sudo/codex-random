"""Two sampling views of a single-server first-come, first-served trajectory."""
import argparse
import csv
import io
import json
import math
import random
from collections import Counter, deque
from pathlib import Path

CONDITIONS = ("poisson", "renewal", "alternating")


def trajectory(condition, end, seed):
    if condition not in CONDITIONS or not math.isfinite(end) or end <= 0:
        raise ValueError("choose a known condition and a finite positive end")
    arrivals = random.Random(f"{condition}/{seed}/arrival")
    services = random.Random(f"{condition}/{seed}/service")
    instant = 0.0
    if condition == "alternating":
        # Independent Poisson increments in disjoint piecewise-constant blocks.
        for block in range(math.ceil(end / 20)):
            instant = 20.0 * block
            rate = 1.2 if block % 2 == 0 else 0.1
            boundary = min(end, instant + 20)
            while True:
                instant += arrivals.expovariate(rate)
                if instant >= boundary:
                    break
                yield instant, services.expovariate(1)
        return
    while True:
        if condition == "renewal":
            instant += arrivals.uniform(1.6, 2.4)
            service = 1.4
        else:
            instant += arrivals.expovariate(0.65)
            service = services.expovariate(1)
        if instant >= end:
            break
        yield instant, service


def read_trace(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        rows = csv.reader(source, strict=True)
        if next(rows, []) != ["arrival", "service"]:
            raise ValueError("expected CSV header arrival,service")
        for fields in rows:
            if len(fields) != 2:
                raise ValueError(f"CSV line {rows.line_num}: expected two fields")
            try:
                yield float(fields[0]), float(fields[1])
            except ValueError as error:
                raise ValueError(f"CSV line {rows.line_num}: invalid number") from error


def trace_csv(jobs):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["arrival", "service"])
    writer.writerows(jobs)
    return output.getvalue()


def schedule(jobs, end):
    """Replay FCFS service while validating the complete input sequence."""
    last_arrival = -1.0
    available = 0.0
    for index, (arrival, service) in enumerate(jobs, start=1):
        if not (math.isfinite(arrival) and arrival >= 0 and
                math.isfinite(service) and service > 0 and arrival >= last_arrival):
            raise ValueError(f"job {index}: need ordered nonnegative finite arrivals and positive finite services")
        last_arrival = arrival
        if arrival >= end:
            continue
        service_start = max(available, arrival)
        finish = service_start + service
        if not math.isfinite(finish) or finish <= service_start:
            raise ValueError(f"job {index}: completion exceeds clock precision or range")
        yield arrival, service_start, finish
        available = finish


def measure(jobs, start, end):
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
        raise ValueError("window requires finite 0 <= start < end")
    departures = deque()
    counts = Counter()
    durations = Counter()
    cursor = start

    def advance(until):
        nonlocal cursor
        stop = max(start, min(end, until))
        if stop > cursor:
            durations[len(departures)] += stop - cursor
            cursor = stop

    for arrival, _, finish in schedule(jobs, end):
        while departures and departures[0] <= arrival:
            advance(departures[0])
            departures.popleft()
        advance(arrival)
        if arrival >= start:
            counts[len(departures)] += 1
        departures.append(finish)
    while departures and departures[0] < end:
        advance(departures[0])
        departures.popleft()
    advance(end)

    number = counts.total()
    width = end - start
    time_busy = 1 - durations[0] / width
    arrival_busy = 1 - counts[0] / number if number else None
    histogram = [
        dict(occupancy=state, arrivals=counts[state], duration=durations[state],
             arrival_fraction=counts[state] / number if number else None,
             time_fraction=durations[state] / width)
        for state in sorted(counts.keys() | durations.keys())
    ]
    return dict(window=[start, end], arrival_count=number, arrival_busy=arrival_busy,
                time_busy=time_busy, paired_gap=arrival_busy - time_busy if number else None,
                histogram=histogram)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sample = sub.add_parser("generate", help="write a synthetic arrival/service CSV")
    sample.add_argument("condition", choices=CONDITIONS)
    sample.add_argument("--end", type=float, required=True)
    sample.add_argument("--seed", type=int, default=3100)
    analyze = sub.add_parser("measure", help="read a trace and print paired occupancy JSON")
    analyze.add_argument("trace", type=Path)
    analyze.add_argument("--start", type=float, default=0)
    analyze.add_argument("--end", type=float, required=True)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            print(trace_csv(trajectory(args.condition, args.end, args.seed)), end="")
        else:
            print(json.dumps(measure(read_trace(args.trace), args.start, args.end), indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"queue-lens: {error}\n")


if __name__ == "__main__":
    main()
