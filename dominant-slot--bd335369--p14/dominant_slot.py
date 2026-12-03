"""Offline classical CAN base-frame prefix simulator. Python 3.10+."""
import argparse
from collections import deque
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys

from compare_tail import compare_reports, render_comparison


@dataclass(frozen=True)
class Frame:
    name: str
    station: str
    arrival: int
    identifier: int
    kind: str

    def bits(self):
        return (0, *(int(c) for c in f"{self.identifier:011b}"), int(self.kind == "remote"))


FIELDS = ("SOF", *(f"ID{n}" for n in range(10, -1, -1)), "RTR")


def parse_scenario(data):
    if not isinstance(data, dict) or set(data) != {"tail_ticks", "frames"}:
        raise ValueError("scenario requires exactly tail_ticks and frames")
    tail = data["tail_ticks"]
    if type(tail) is not int or tail < 0:
        raise ValueError("tail_ticks must be a nonnegative integer")
    if not isinstance(data["frames"], list):
        raise ValueError("frames must be a list")
    frames, names = [], set()
    for index, row in enumerate(data["frames"], 1):
        if not isinstance(row, dict) or set(row) != {"name", "station", "arrival", "id", "kind"}:
            raise ValueError(f"frame {index} requires name, station, arrival, id and kind")
        name, station, arrival, identifier, kind = (row[k] for k in
                                                  ("name", "station", "arrival", "id", "kind"))
        for key, value in (("name", name), ("station", station)):
            if not isinstance(value, str) or not re.fullmatch(r"[\w.-]+", value):
                raise ValueError(f"frame {index}: {key} must use letters, numbers, dots, dashes or underscores")
        if name in names:
            raise ValueError(f"frame {index}: duplicate name {name}")
        names.add(name)
        if type(arrival) is not int or arrival < 0:
            raise ValueError(f"{name}: arrival must be a nonnegative integer")
        if isinstance(identifier, str) and re.fullmatch(r"0[xX][0-9a-fA-F]{1,3}", identifier):
            identifier = int(identifier, 16)
        if type(identifier) is not int or not 0 <= identifier <= 2047:
            raise ValueError(f"{name}: id must be a standard identifier (0 through 2047)")
        if kind not in ("data", "remote"):
            raise ValueError(f"{name}: kind must be data or remote")
        frames.append(Frame(name, station, arrival, identifier, kind))
    return tail, frames


def arbitrate(candidates, start):
    """Track the shared prefix of all surviving nodes. Physical ticks begin at start."""
    active = {frame.name: frame.bits() for frame in candidates}
    if not active:
        raise ValueError("arbitration requires at least one candidate")
    ticks = []
    previous, run = None, 0
    for logical, field in enumerate(FIELDS):
        if run == 5:
            complement = 1 - previous
            ticks.append(dict(tick=start + len(ticks), logical=None, field="STUFF",
                              drives=dict.fromkeys(active, complement), bus=complement, lost=[]))
            previous, run = complement, 1
        drives = {name: bits[logical] for name, bits in active.items()}
        bus = min(drives.values())
        lost = [name for name, bit in drives.items() if bit != bus]
        ticks.append(dict(tick=start + len(ticks), logical=logical, field=field,
                          drives=drives, bus=bus, lost=lost))
        for name in lost:
            del active[name]
        run = run + 1 if previous == bus else 1
        previous = bus
    return ticks, list(active)


def simulate(tail, frames):
    queues = {}
    for frame in sorted(frames, key=lambda f: f.arrival):
        queues.setdefault(frame.station, deque()).append(frame)
    rounds, delivered = [], []
    attempts = {f.name: 0 for f in frames}
    now = 0
    while queues:
        now = max(now, min(q[0].arrival for q in queues.values()))
        candidates = [q[0] for q in queues.values() if q[0].arrival <= now]
        for frame in candidates:
            attempts[frame.name] += 1
        ticks, survivors = arbitrate(candidates, now)
        end = ticks[-1]["tick"] + 1
        resolved = len(survivors) == 1
        next_open = end + tail if resolved else None
        exits = [{"frame": name, "field": t["field"], "logical": t["logical"], "tick": t["tick"]}
                 for t in ticks for name in t["lost"]]
        rounds.append(dict(number=len(rounds) + 1, start=now, prefix_end=end,
                           candidates=[f.name for f in candidates], ticks=ticks, losses=exits,
                           outcome="winner" if resolved else "tie", survivors=survivors,
                           next_open=next_open, retry=[e["frame"] for e in exits]))
        if not resolved:
            break
        winner = next(f for f in candidates if f.name == survivors[0])
        delivered.append(winner.name)
        q = queues[winner.station]
        q.popleft()
        if not q:
            del queues[winner.station]
        now = next_open
    return dict(schema=1, tail_ticks=tail, frames=[asdict(f) for f in frames], rounds=rounds,
                status="tie" if queues else "drained", arbitration_wins=delivered,
                pending=[f.name for q in queues.values() for f in q], attempts=attempts)


def render(report):
    lines = [f"DOMINANT SLOT  ·  tail={report['tail_ticks']} ticks",
             "Physical tick is absolute; logical 0=SOF, 1..11=ID10..ID0, 12=RTR.",
             "STUFF consumes one tick. A dot means the sender already withdrew."]
    for f in report["frames"]:
        lines.append(f"  {f['name']} @ {f['station']}  arrival={f['arrival']}  "
                     f"ID=0x{f['identifier']:03X}  {f['kind']}")
    previous_open = 0
    for r in report["rounds"]:
        if previous_open < r["start"]:
            lines.append(f"\nIdle [{previous_open}, {r['start']})")
        names = r["candidates"]
        lines.append(f"\nRound {r['number']}  ·  start={r['start']}  candidates={', '.join(names)}")
        widths = [max(len(name), 1) for name in names]
        lines.append("  tick logical field   " + " ".join(names) + "  | bus  withdraw")
        for t in r["ticks"]:
            logical = "-" if t["logical"] is None else str(t["logical"])
            values = " ".join(str(t["drives"].get(n, ".")).rjust(w) for n, w in zip(names, widths))
            lines.append(f"{t['tick']:6d} {logical:>7} {t['field']:<7} {values}  |"
                         f"  {t['bus']}   {', '.join(t['lost'])}")
        who = ", ".join(r["survivors"])
        if r["next_open"] is None:
            lines.append(f"  TIE at RTR: {who}. Simulation stops with pending frames.")
        else:
            previous_open = r["next_open"]
            lines.append(f"  WON: {who}. Reserved tail [{r['prefix_end']}, {previous_open}).")
        if r["retry"]:
            when = "unresolved" if r["next_open"] is None else str(r["next_open"])
            lines.append(f"  Retry @ {when}: {', '.join(r['retry'])}")
    lines.extend([f"\nStatus: {report['status']}",
                  "Arbitration wins: " + (", ".join(report["arbitration_wins"]) or "(none)"),
                  "Pending: " + (", ".join(report["pending"]) or "(none)")])
    return "\n".join(line.rstrip() for line in lines)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def verify_value(actual, expected, path="$"):
    """Compare JSON semantics, including boolean versus integer and every saved tick."""
    if type(actual) is not type(expected):
        raise ValueError(f"replay mismatch at {path}: expected {type(expected).__name__}")
    if isinstance(expected, dict):
        for key in expected:
            if key not in actual:
                raise ValueError(f"replay mismatch at {path}.{key}: missing field")
            verify_value(actual[key], expected[key], f"{path}.{key}")
        for key in actual.keys() - expected.keys():
            raise ValueError(f"replay mismatch at {path}.{key}: unexpected field")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"replay mismatch at {path}: expected {len(expected)} entries")
        for i, (item, reference) in enumerate(zip(actual, expected)):
            verify_value(item, reference, f"{path}[{i}]")
    elif actual != expected:
        raise ValueError(f"replay mismatch at {path}: saved {actual!r}, computed {expected!r}")


def open_input(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or "schema" not in data:
        return simulate(*parse_scenario(data)), False
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("unsupported replay schema (expected 1)")
    if not isinstance(data.get("frames"), list):
        raise ValueError("schema 1 replay requires a frames list")
    rows = []
    for index, saved in enumerate(data["frames"], 1):
        if not isinstance(saved, dict) or "identifier" not in saved or "id" in saved:
            raise ValueError(f"replay frame {index} requires its normalized identifier")
        row = saved.copy()
        row["id"] = row.pop("identifier")
        rows.append(row)
    report = simulate(*parse_scenario({"frames": rows, "tail_ticks": data.get("tail_ticks")}))
    verify_value(data, report)
    return report, True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, help="local scenario or exported schema 1 replay")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--compare-tail", type=int, metavar="TICKS",
                        help="compare the same traffic with another nonnegative tail duration")
    args = parser.parse_args(argv)
    if args.compare_tail is not None and args.compare_tail < 0:
        parser.error("--compare-tail requires a nonnegative integer")
    try:
        result, verified = open_input(args.scenario)
    except (ValueError, OSError) as error:
        print(f"dominant-slot: {error}", file=sys.stderr)
        return 2
    if verified:
        print(f"Verified schema 1 replay: {len(result['rounds'])} rounds, {result['status']}.", file=sys.stderr)
    formatter = render
    if args.compare_tail is not None:
        frames = [Frame(**row) for row in result["frames"]]
        variant = simulate(args.compare_tail, frames)
        result = compare_reports(result, variant)
        formatter = render_comparison
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json" else formatter(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
