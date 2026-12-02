"""Replay FIFO arrivals on a unit-rate nonpreemptive server."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Packet:
    seq: int
    arrival: int
    flow: str
    size: int


@dataclass(frozen=True)
class Event:
    packet: Packet
    start: int
    end: int


@dataclass
class Run:
    events: list[Event]
    visits: int
    empty_visits: int


def read_trace(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["arrival", "flow", "bytes"]:
        raise ValueError("expected CSV header arrival,flow,bytes")
    packets = []
    for row in reader:
        try:
            arrival, flow, size = row
            arrival, size = int(arrival), int(size)
            if arrival < 0 or size <= 0 or not flow.strip():
                raise ValueError
            if packets and arrival < packets[-1].arrival:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f"invalid or out-of-order arrival at CSV line {reader.line_num}") from exc
        packets.append(Packet(len(packets) + 1, arrival, flow, size))
    if not packets:
        raise ValueError("empty trace")
    return packets


def replay(packets, quantum=None):
    if not packets or quantum is not None and quantum < 1:
        raise ValueError("provide records and a positive DRR quantum")
    waiting = defaultdict(deque)
    active = deque()
    credit = Counter()
    events = []
    index = now = visits = empty_visits = failed = 0

    def admit():
        nonlocal index
        while index < len(packets) and packets[index].arrival <= now:
            packet = packets[index]
            queue = waiting[packet.flow]
            if not queue:
                active.append(packet.flow)
            queue.append(packet)
            index += 1

    while index < len(packets) or active:
        if not active:
            now = max(now, packets[index].arrival)
            admit()
        flow = active.popleft()
        queue = waiting[flow]
        visits += 1
        if quantum is not None:
            credit[flow] += quantum
            if queue[0].size > credit[flow]:
                active.append(flow)
                empty_visits += 1
                failed += 1
                if failed == len(active):
                    # Bulk-account complete rotations in which *every* head
                    # still fails. No service means no clock or arrival change.
                    skip = min((waiting[f][0].size - credit[f] - 1) // quantum for f in active)
                    for f in active:
                        credit[f] += skip * quantum
                    visits += skip * len(active)
                    empty_visits += skip * len(active)
                    failed = 0
                continue
        failed = 0
        while queue:
            packet = queue.popleft()
            if quantum is not None:
                credit[flow] -= packet.size
            ended = not queue
            if ended:
                credit[flow] = 0
            finish = now + packet.size
            events.append(Event(packet, now, finish))
            now = finish
            admit()
            if ended:
                break
            if quantum is None or queue[0].size > credit[flow]:
                active.append(flow)
                break
    return Run(events, visits, empty_visits)


def window(run, horizon):
    """Cut partial service; certify nonempty byte backlog throughout [0, horizon)."""
    if not 0 < horizon <= run.events[-1].end:
        raise ValueError("window must fall inside the simulated duration")
    # FIFO ordering within each flow makes the next packet in its own
    # service ledger sufficient to certify replenishment at each departure.
    next_arrival = {}
    exhausted_until = {}
    for e in reversed(run.events):
        exhausted_until[e.packet.seq] = next_arrival.get(e.packet.flow)
        next_arrival[e.packet.flow] = e.packet.arrival
    continuous = all(first == 0 for first in next_arrival.values())
    initial = Counter()
    for e in run.events:
        initial[e.packet.flow] += e.packet.size if e.packet.arrival == 0 else 0
    count = len(initial)
    sent = dict.fromkeys(initial, 0)
    lag_numerator = 0
    for e in run.events:
        if e.start >= horizon:
            break
        end = min(e.end, horizon)
        if e.end < horizon:
            following = exhausted_until[e.packet.seq]
            if following is None or following > e.end:
                continuous = False
        sent[e.packet.flow] += end - e.start
        lag_numerator = max(lag_numerator, end - count * min(sent.values()))
    certified = all(initial[f] > sent[f] for f in initial)
    error = max(abs(count * b - horizon) for b in sent.values()) / (count * horizon)
    return {"horizon": horizon, "bytes": sent, "initial_backlog_certified": certified,
            "continuous_backlog_certified": continuous,
            "max_share_error": error if continuous else None,
            "peak_lag_bytes": lag_numerator / count if continuous else None}


def metrics(run):
    total = sum(e.packet.size for e in run.events)
    end = run.events[-1].end
    probes = [e.start - e.packet.arrival for e in run.events if e.packet.flow == "probe"]
    return {"records": len(run.events), "bytes": total, "finish": end,
            "rate_bytes_per_tick": total/end, "visits": run.visits,
            "empty_visits": run.empty_visits, "probe_wait_ticks": probes}


def write_events(stream, run):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["seq","arrival","flow","bytes","start","end","wait"])
    for e in run.events:
        p = e.packet
        writer.writerow([p.seq,p.arrival,p.flow,p.size,e.start,e.end,e.start-p.arrival])


def main(argv=None):
    from study import scenarios, trace_csv, study

    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    gen = cmds.add_parser("trace", help="print a frozen study trace as CSV")
    gen.add_argument("case", choices=scenarios())
    sim = cmds.add_parser("replay", help="measure a CSV trace")
    sim.add_argument("input", type=Path)
    sim.add_argument("--policy", choices=["rr", "drr"], required=True)
    sim.add_argument("--quantum", type=int, help="positive quantum in bytes for DRR")
    sim.add_argument("--window", type=int, help="measure service from 0 to this tick")
    sim.add_argument("--events", type=Path, help="save the event ledger as CSV")
    exp = cmds.add_parser("study", help="recreate all frozen trials in a directory")
    exp.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "trace":
            sys.stdout.write(trace_csv(args.case))
        elif args.cmd == "study":
            print(json.dumps(study(args.out), ensure_ascii=False, indent=2))
        else:
            if (args.policy == "drr") != (args.quantum is not None):
                raise ValueError("supply --quantum exactly when --policy drr")
            with args.input.open(newline="", encoding="utf-8") as stream:
                packets = read_trace(stream)
            result = replay(packets, args.quantum)
            summary = metrics(result)
            if args.window is not None:
                summary["window"] = window(result, args.window)
            if args.events:
                if args.events.exists() and args.events.samefile(args.input):
                    raise ValueError("input and events paths must differ")
                with args.events.open("w", newline="", encoding="utf-8") as stream:
                    write_events(stream, result)
            print(json.dumps(summary, indent=2, ensure_ascii=False))
    except (ValueError, csv.Error, OSError) as exc:
        parser.exit(2, f"byte-turn: {exc}\n")


if __name__ == "__main__":
    main()
