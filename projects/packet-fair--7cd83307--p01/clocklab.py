"""Replay deterministic arrivals in a one-byte-per-tick, nonpreemptive link."""
import argparse
import csv
from collections import defaultdict, deque
from dataclasses import dataclass
import json
import math
from pathlib import Path


@dataclass(frozen=True)
class Packet:
    ident: int
    flow: str
    arrival: int
    size: int


@dataclass(frozen=True)
class Service:
    packet: Packet
    start: int
    finish: int
    credit_after_charge: int | None


def schedule(packets, policy, quantum):
    """Yield service records in dispatch order. Stable input order breaks arrival ties."""
    if policy not in ("rr", "drr") or type(quantum) is not int or quantum < 1:
        raise ValueError("choose rr or drr and a positive integer quantum")
    incoming = sorted(packets, key=lambda p: p.arrival)
    if any(type(p.arrival) is not int or p.arrival < 0 or type(p.size) is not int
           or p.size <= 0 or not p.flow for p in incoming):
        raise ValueError("invalid packet arrival, size, or flow")
    if len({p.ident for p in incoming}) != len(incoming):
        raise ValueError("duplicate packet identifier")
    active = deque()
    queues = defaultdict(deque)
    credit = {}
    index = now = 0
    while active or index < len(incoming):
        if not active:
            now = max(now, incoming[index].arrival)
        while index < len(incoming) and incoming[index].arrival <= now:
            packet = incoming[index]
            queue = queues[packet.flow]
            if not queue:
                active.append(packet.flow)
                credit[packet.flow] = quantum
            queue.append(packet)
            index += 1

        if policy == "drr":
            # A complete rotation of ineligible heads changes credit only.
            # Collapse equivalent zero-time rotations for tiny quantum sizes.
            failed = 0
            while queues[active[0]][0].size > credit[active[0]]:
                flow = active[0]
                credit[flow] += quantum
                active.rotate(-1)
                failed += 1
                if failed == len(active):
                    extra = min(max(0, (queues[f][0].size - credit[f] + quantum - 1)
                                    // quantum) for f in active)
                    for f in active:
                        credit[f] += extra * quantum
                    failed = 0

        flow = active[0]
        packet = queues[flow].popleft()
        remainder = None
        if policy == "drr":
            credit[flow] -= packet.size
            remainder = credit[flow]
        if not queues[flow]:
            active.popleft()
            del credit[flow]
        elif policy == "rr":
            active.rotate(-1)
        finish = now + packet.size
        yield Service(packet, now, finish, remainder)
        now = finish


def percentile(values, proportion):
    """Nearest-rank quantile."""
    return sorted(values)[math.ceil(len(values) * proportion) - 1]


def summarize(trace, horizon):
    if horizon <= 0:
        raise ValueError("horizon must be positive")
    service, waits = defaultdict(int), defaultdict(list)
    for record in trace:
        p = record.packet
        if p.arrival < horizon:
            waits[p.flow].append(record.start - p.arrival)
            service[p.flow] += max(0, min(record.finish, horizon) - record.start)
    busy = sum(service.values())
    return {"horizon": horizon, "busy_bytes": busy, "flows": {
        f: {"arrivals": len(waits[f]), "service_bytes": service[f],
            "busy_share": service[f] / busy, "p95_queue_wait": percentile(waits[f], .95)}
        for f in sorted(waits)}}


def read_packets(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["arrival", "flow", "bytes"]:
            raise ValueError("expected CSV header arrival,flow,bytes")
        packets = []
        for ident, row in enumerate(reader):
            try:
                if None in row or not row["flow"].strip():
                    raise ValueError()
                packets.append(Packet(ident, row["flow"].strip(), int(row["arrival"]), int(row["bytes"])))
            except (ValueError, AttributeError, TypeError) as exc:
                raise ValueError(f"invalid CSV record at line {reader.line_num}") from exc
        return packets


def check_destinations(source, out):
    paths = [source, out / "service.csv", out / "summary.json"]
    for index, first in enumerate(paths):
        for second in paths[index + 1:]:
            if first.resolve() == second.resolve() or (
                first.exists() and second.exists() and first.samefile(second)
            ):
                raise ValueError(f"paths alias each other: {first} and {second}")


def replay(path, quantum, horizon, out):
    check_destinations(path, out)
    packets = read_packets(path)
    runs = {policy: list(schedule(packets, policy, quantum)) for policy in ("rr", "drr")}
    report = {policy: summarize(trace, horizon) for policy, trace in runs.items()}
    out.mkdir(parents=True, exist_ok=True)
    with (out / "service.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["policy", "id", "flow", "arrival", "bytes", "start", "finish",
                         "wait", "credit_after_charge"])
        for policy, trace in runs.items():
            for r in trace:
                p = r.packet
                writer.writerow([policy, p.ident, p.flow, p.arrival, p.size, r.start, r.finish,
                                 r.start - p.arrival, r.credit_after_charge])
    payload = json.dumps(report, indent=2) + "\n"
    (out / "summary.json").write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arrivals", type=Path, help="CSV with arrival,flow,bytes")
    parser.add_argument("--quantum", type=int, default=1500)
    parser.add_argument("--horizon", type=int, default=96000)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        replay(args.arrivals, args.quantum, args.horizon, args.out)
    except (OSError, ValueError) as error:
        parser.exit(2, f"replay failed: {error}\n")
