"""Discrete dual-clock FIFO. Every assignment in step reads the same pre-edge state."""
import argparse
import json
import sys
from collections import Counter, deque
from dataclasses import asdict, dataclass
from pathlib import Path

from waveform import export_vcd


def gray(value):
    return value ^ (value >> 1)


@dataclass(frozen=True)
class Event:
    t: int
    edges: str
    put: int | None = None
    take: bool = False


@dataclass(frozen=True)
class State:
    mem: tuple
    wb: int = 0
    rb: int = 0
    r_to_w1: int = 0
    r_to_w2: int = 0
    w_to_r1: int = 0
    w_to_r2: int = 0
    full: bool = False
    empty: bool = True


@dataclass(frozen=True)
class Transfer:
    wrote: bool
    read: bool
    out: int | None


def step(s, e):
    depth = len(s.mem)
    we, re = "W" in e.edges, "R" in e.edges
    wrote = we and e.put is not None and not s.full
    read = re and e.take and not s.empty
    wb = (s.wb + wrote) % (2*depth)
    rb = (s.rb + read) % (2*depth)
    mem = s.mem
    if wrote:
        addr = s.wb % depth
        mem = mem[:addr] + (e.put,) + mem[addr+1:]
    out = s.mem[s.rb % depth] if read else None
    full_mask = depth | (depth >> 1)
    return State(
        mem, wb, rb,
        gray(s.rb) if we else s.r_to_w1, s.r_to_w1 if we else s.r_to_w2,
        gray(s.wb) if re else s.w_to_r1, s.w_to_r1 if re else s.w_to_r2,
        gray(wb) == (s.r_to_w2 ^ full_mask) if we else s.full,
        gray(rb) == s.w_to_r2 if re else s.empty,
    ), Transfer(wrote, read, out)


class Violation(Exception):
    """A recorded transfer disagrees with the independent queue."""


def audit(queue, depth, event, transfer):
    """Only observed transfers affect the independent deque. Check pre-edge legality."""
    before = len(queue)
    if transfer.read:
        if not before:
            raise Violation(f"t={event.t}: accepted read on empty queue")
        expected = queue.popleft()
        if transfer.out != expected:
            raise Violation(f"t={event.t}: expected {expected}, read {transfer.out}")
    if transfer.wrote:
        if before == depth:
            raise Violation(f"t={event.t}: accepted write on full queue")
        queue.append(event.put)


def parse(doc):
    if not isinstance(doc, dict) or set(doc) != {"depth", "events"}:
        raise ValueError("expected an object with depth and events")
    depth = doc["depth"]
    if type(depth) != int or not (2 <= depth <= 65536) or depth & (depth - 1):
        raise ValueError("depth must be a power of two from 2 through 65536")
    if not isinstance(doc["events"], list):
        raise ValueError("events must be a list")
    events = []
    for i, row in enumerate(doc["events"]):
        if not isinstance(row, dict) or not {"t","edges"} <= row.keys() <= {"t","edges","put","take"}:
            raise ValueError(f"events[{i}]: expected t, edges, optional put and take")
        t, edges = row["t"], row["edges"]
        if type(t) != int or t < 0 or (events and t <= events[-1].t):
            raise ValueError(f"events[{i}].t must be a strictly increasing nonnegative integer")
        if edges not in ("W","R","WR"):
            raise ValueError(f"events[{i}].edges must be W, R or WR")
        if "put" in row and ("W" not in edges or type(row["put"]) != int or not 0 <= row["put"] <= 65535):
            raise ValueError(f"events[{i}].put requires W and an integer from 0 through 65535")
        if "take" in row and ("R" not in edges or type(row["take"]) != bool):
            raise ValueError(f"events[{i}].take requires R and a boolean")
        events.append(Event(**row))
    return depth, events


def run(depth, events):
    s = State((None,)*depth)
    queue = deque()
    totals = Counter(dict(writes=0, reads=0, collisions=0, simultaneous_transfers=0,
                          write_wraps=0, read_wraps=0, blocked_full=0, blocked_empty=0,
                          conservative_writes=0, conservative_reads=0, peak_occupancy=0))
    trace = []
    for e in events:
        before = len(queue)
        nxt, transfer = step(s, e)
        audit(queue, depth, e, transfer)
        totals["writes"] += transfer.wrote
        totals["reads"] += transfer.read
        if totals["writes"] - totals["reads"] != len(queue):
            raise Violation(f"t={e.t}: accepted counts disagree with queue length")
        totals["collisions"] += e.edges == "WR"
        totals["simultaneous_transfers"] += transfer.read and transfer.wrote
        totals["write_wraps"] += nxt.wb < s.wb
        totals["read_wraps"] += nxt.rb < s.rb
        w_blocked = e.put is not None and not transfer.wrote
        r_blocked = e.take and not transfer.read
        totals["blocked_full"] += w_blocked
        totals["blocked_empty"] += r_blocked
        totals["conservative_writes"] += w_blocked and before < depth
        totals["conservative_reads"] += r_blocked and before > 0
        totals["peak_occupancy"] = max(totals["peak_occupancy"], len(queue))
        trace.append(dict(t=e.t, edges=e.edges, put=e.put, take=e.take,
                          pre_full=s.full, pre_empty=s.empty, before=before, **asdict(transfer),
                          after=len(queue), wb=nxt.wb, rb=nxt.rb, wg=gray(nxt.wb), rg=gray(nxt.rb),
                          r_to_w1=nxt.r_to_w1, r_to_w2=nxt.r_to_w2, w_to_r1=nxt.w_to_r1,
                          w_to_r2=nxt.w_to_r2, full=nxt.full, empty=nxt.empty))
        s = nxt
    return dict(depth=depth, trace=trace, summary=dict(totals), remaining=list(queue))


def table(report):
    print("   t edge    put take   pop    occ  F/E pre>post   W bin:gray   R bin:gray    R→W 1/2    W→R 1/2")
    for r in report["trace"]:
        def flag(f, e):
            return str(int(f))+str(int(e))
        def action(value, accepted):
            return "·" if value is None else f"{value}{'+' if accepted else '×'}"
        f = flag(r["pre_full"], r["pre_empty"]) + ">" + flag(r["full"], r["empty"])
        print(f"{r['t']:4} {r['edges']:>4} {action(r['put'],r['wrote']):>6} "
              f"{action(1 if r['take'] else None,r['read']):>4} {str(r['out'] if r['read'] else '·'):>5} "
              f"{r['before']:2}>{r['after']:<2} {f:>12} {r['wb']:5}:{r['wg']:<5} "
              f"{r['rb']:5}:{r['rg']:<5} {r['r_to_w1']:4}/{r['r_to_w2']:<4} "
              f"{r['w_to_r1']:4}/{r['w_to_r2']:<4}")
    print("Summary", json.dumps(report["summary"], sort_keys=True))
    print("Remaining", report["remaining"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON event trace; use - for stdin")
    parser.add_argument("--json", action="store_true", help="emit full JSON report")
    parser.add_argument("--vcd", type=Path, help="save waveforms; print summary unless --json is set")
    args = parser.parse_args()
    try:
        source = sys.stdin.read() if str(args.input) == "-" else args.input.read_text(encoding="utf-8")
        report = run(*parse(json.loads(source)))
        if args.vcd:
            if str(args.input) != "-" and args.input.resolve() == args.vcd.resolve():
                raise ValueError("use a separate output path for VCD")
            export_vcd(args.vcd,report)
    except (OSError, ValueError, Violation) as err:
        parser.exit(2, f"ferry: {err}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.vcd:
        print(f"{args.vcd} ({len(report['trace'])} events)")
        print(json.dumps(report["summary"], sort_keys=True))
    else:
        table(report)


if __name__ == "__main__":
    main()
