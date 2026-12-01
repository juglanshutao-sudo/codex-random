"""Integer-time FIFO group commit simulator. One writer, durable ack at completion."""
import argparse
from bisect import bisect_right
import csv
from dataclasses import asdict, dataclass
import json
import tempfile
from pathlib import Path


@dataclass(frozen=True)
class Request:
    request_id: str
    arrival_us: int
    records: int


@dataclass(frozen=True)
class Policy:
    mode: str
    capacity: int
    window_us: int = 0

    @property
    def label(self):
        if self.mode == "deadline":
            return f"deadline-{self.window_us}"
        return self.mode


@dataclass(frozen=True)
class Batch:
    batch: int
    first_request: str
    last_request: str
    size: int
    records: int
    trigger: str
    eligible_us: int
    start_us: int
    ack_us: int
    queued_before_dispatch: int


@dataclass(frozen=True)
class Confirmation:
    request_id: str
    arrival_us: int
    records: int
    batch: int
    start_us: int
    ack_us: int
    busy_wait_us: int
    idle_wait_us: int
    service_us: int
    latency_us: int


def load_trace(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not {"request_id", "arrival_us", "records"}.issubset(reader.fieldnames or []):
            raise ValueError("trace needs columns request_id, arrival_us, records")
        rows = []
        for line, row in enumerate(reader, 2):
            try:
                rows.append(Request(row["request_id"], int(row["arrival_us"]), int(row["records"])))
            except (TypeError, ValueError) as err:
                raise ValueError(f"line {line}: arrival_us and records must be integers") from err
    return rows


def write_csv(path, rows):
    if not rows:
        raise ValueError("cannot infer CSV columns from an empty result")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def replay(requests, policy, setup_us, per_record_us, close_us):
    if not requests:
        raise ValueError("trace must contain at least one request")
    if policy.mode not in {"single", "eager", "count", "deadline"}:
        raise ValueError("unknown policy")
    if policy.capacity < 1 or policy.window_us < 0 or min(setup_us, per_record_us) < 0:
        raise ValueError("capacity must be positive and times nonnegative")
    ids = [r.request_id for r in requests]
    arrivals = [r.arrival_us for r in requests]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and i.strip() for i in ids):
        raise ValueError("request IDs must be present and unique")
    if arrivals[0] < 0 or any(b < a for a, b in zip(arrivals, arrivals[1:])):
        raise ValueError("arrivals must be nonnegative and nondecreasing")
    if close_us < arrivals[-1] or any(r.records < 1 for r in requests):
        raise ValueError("close must follow all arrivals; record counts must be positive")

    capacity = 1 if policy.mode == "single" else policy.capacity
    batches, confirmations = [], []
    starts, ends, busy_prefix = [], [], [0]
    head = available = 0
    while head < len(requests):
        first = arrivals[head]
        if policy.mode in {"eager", "single"}:
            eligible, trigger = first, policy.mode
        else:
            # Threshold > deadline > close for exact ties.
            candidates = [(close_us, 2, "close")]
            if head + capacity <= len(requests):
                candidates.append((arrivals[head + capacity - 1], 0, "count"))
            if policy.mode == "deadline":
                candidates.append((first + policy.window_us, 1, "deadline"))
            eligible, _, trigger = min(candidates)
        start = max(available, eligible)
        arrived = bisect_right(arrivals, start)
        stop = min(arrived, head + capacity)
        group = requests[head:stop]
        records = sum(r.records for r in group)
        service = setup_us + per_record_us * records
        ack = start + service
        batch_id = len(batches) + 1
        batches.append(Batch(batch_id, group[0].request_id, group[-1].request_id,
                             len(group), records, trigger, eligible, start, ack, arrived - head))
        for r in group:
            # Previous device service intersecting [arrival, start), including partial service.
            completed = bisect_right(ends, r.arrival_us)
            busy_at_arrival = busy_prefix[completed]
            if completed < len(starts):
                busy_at_arrival += max(0, r.arrival_us - starts[completed])
            busy_wait = busy_prefix[-1] - busy_at_arrival
            idle_wait = start - r.arrival_us - busy_wait
            confirmations.append(Confirmation(r.request_id, r.arrival_us, r.records,
                                 batch_id, start, ack, busy_wait, idle_wait, service,
                                 ack - r.arrival_us))
        starts.append(start)
        ends.append(ack)
        busy_prefix.append(busy_prefix[-1] + service)
        available = ack
        head = stop
    return batches, confirmations


def summary(batches, confirmations):
    latencies = sorted(c.latency_us for c in confirmations)
    n = len(confirmations)
    duration = batches[-1].ack_us - confirmations[0].arrival_us
    return {
        "requests": n, "flushes": len(batches),
        "p50_us": latencies[(50*n + 99)//100 - 1],
        "p99_us": latencies[(99*n + 99)//100 - 1],
        "max_us": latencies[-1],
        "peak_queued": max(b.queued_before_dispatch for b in batches),
        "device_busy_us": sum(b.ack_us - b.start_us for b in batches),
        "elapsed_us": duration,
        "end_to_end_per_s": round(n*1_000_000 / duration, 3) if duration else None,
        "total_busy_wait_us": sum(c.busy_wait_us for c in confirmations),
        "total_idle_wait_us": sum(c.idle_wait_us for c in confirmations),
    }


def publish_report(destination, batches, confirmations, encoded):
    """Publish the three report files together; identical retries are harmless."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staged = Path(temp) / "report"
        staged.mkdir()
        write_csv(staged / "batches.csv", [asdict(b) for b in batches])
        write_csv(staged / "requests.csv", [asdict(c) for c in confirmations])
        (staged / "summary.json").write_text(encoded + "\n", encoding="utf-8")
        try:
            staged.rename(destination)
        except OSError as err:
            if destination.is_symlink() or not destination.is_dir():
                raise
            expected = {p.name for p in staged.iterdir()}
            supplied = {p.name for p in destination.iterdir()}
            if supplied == expected and all(
                (destination / name).is_file() and not (destination / name).is_symlink()
                and (destination / name).read_bytes() == (staged / name).read_bytes()
                for name in expected
            ):
                return
            raise ValueError(f"output contains different data: {destination}; choose a new directory") from err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="CSV: request_id,arrival_us,records (sorted)")
    parser.add_argument("--policy", choices=["single", "eager", "count", "deadline"], default="deadline")
    parser.add_argument("--capacity", type=int, default=8)
    parser.add_argument("--window-us", type=int, default=120)
    parser.add_argument("--setup-us", type=int, default=240)
    parser.add_argument("--per-record-us", type=int, default=12)
    parser.add_argument("--close-us", type=int, required=True, help="time producer closes the trace")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        trace = load_trace(args.trace)
        policy = Policy(args.policy, args.capacity, args.window_us)
        batches, confirmations = replay(trace, policy, args.setup_us, args.per_record_us, args.close_us)
        stats = summary(batches, confirmations)
        report = {"policy": asdict(policy), "setup_us": args.setup_us,
                  "per_record_us": args.per_record_us, "close_us": args.close_us, **stats}
        encoded = json.dumps(report, indent=2)
        publish_report(args.out, batches, confirmations, encoded)
        print(encoded)
    except (OSError, ValueError) as err:
        parser.exit(2, f"{parser.prog}: {err}\n")


if __name__ == "__main__":
    main()
