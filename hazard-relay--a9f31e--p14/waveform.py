"""Read flat, binary, 1 ns VCD waveforms produced by Hazard Relay."""
import argparse
from bisect import bisect_right
from dataclasses import dataclass
import json
from pathlib import Path
import re


@dataclass
class Waveform:
    signals: dict
    end: int


def read_vcd(path):
    text = Path(path).read_text(encoding="ascii")
    head, marker, data = text.partition("$enddefinitions $end")
    if not marker or not re.search(r"\$timescale\s+1\s*ns\s+\$end", head):
        raise ValueError("expected a Hazard Relay VCD with a 1 ns timescale")
    symbols = {}
    signals = {}
    for decl in re.findall(r"\$var\s+(.+?)\s+\$end", head, re.S):
        parts = decl.split()
        if len(parts) != 4 or parts[1] != "1":
            raise ValueError("only named scalar wires are supported")
        _, _, symbol, name = parts
        if symbol in symbols or name in signals:
            raise ValueError("duplicate VCD wire")
        symbols[symbol] = name
        signals[name] = []
    time = -1
    for line in data.splitlines():
        line = line.strip()
        if not line or line in ("$dumpvars", "$end"):
            continue
        if line.startswith("#"):
            value = int(line[1:])
            if value < 0 or value < time:
                raise ValueError("VCD times must be nonnegative and ordered")
            time = value
        elif time >= 0 and line[0] in "01" and line[1:] in symbols:
            edges = signals[symbols[line[1:]]]
            if edges and edges[-1][0] == time:
                raise ValueError("multiple samples for a wire at one timestamp")
            value = int(line[0])
            if not edges or edges[-1][1] != value:
                edges.append((time, value))
        else:
            raise ValueError("invalid binary scalar change in VCD")
    if not signals or any(not events or events[0][0] != 0 for events in signals.values()):
        raise ValueError("missing VCD initial wire values")
    return Waveform(signals, time)


def select(wave, names):
    selected = list(dict.fromkeys(names or wave.signals))
    missing = [n for n in selected if n not in wave.signals]
    if missing:
        raise ValueError("unknown VCD wire: " + ", ".join(missing))
    return selected


def differences(wave, first, second):
    """Half-open intervals over which the two observable values disagree."""
    select(wave, [first, second])
    a, b = wave.signals[first], wave.signals[second]
    i = j = 0
    start = None
    intervals = []
    while i < len(a) or j < len(b):
        t = min(a[i][0] if i < len(a) else wave.end + 1,
                b[j][0] if j < len(b) else wave.end + 1)
        if i < len(a) and a[i][0] == t:
            i += 1
        if j < len(b) and b[j][0] == t:
            j += 1
        unequal = a[i-1][1] != b[j-1][1]
        if unequal and start is None:
            start = t
        elif not unequal and start is not None:
            intervals.append((start, t))
            start = None
    if start is not None and start < wave.end:
        intervals.append((start, wave.end))
    return intervals


def measure(wave, names, cursors=None):
    """Measure closed pulses and values at the two optional cursor positions."""
    if cursors is not None:
        left, right = cursors
        if not 0 <= left <= right <= wave.end:
            raise ValueError(f"cursor positions must satisfy 0 <= first <= second <= {wave.end}")
    result = {}
    for name in select(wave, names):
        events = wave.signals[name]
        pulses = [{"level": level, "start_ns": start, "end_ns": end, "width_ns": end-start}
                  for (start, level), (end, _) in zip(events[1:], events[2:])]
        row = {"closed_pulses": pulses}
        if cursors is not None:
            # The value at each cursor includes transitions at exactly that time.
            a = bisect_right(events, (left, 1)) - 1
            b = bisect_right(events, (right, 1)) - 1
            high = 0
            for i in range(a, b+1):
                start, level = events[i]
                end = right if i == b else events[i+1][0]
                high += level * (end - max(left, start))
            row["cursors"] = dict(start_value=events[a][1], end_value=events[b][1],
                                  transitions=b-a, high_ns=high, low_ns=right-left-high)
        result[name] = row
    report = {"end_ns": wave.end, "signals": result}
    if cursors is not None:
        report["window"] = {"from_ns": left, "to_ns": right, "width_ns": right-left}
    return report


def main():
    parser = argparse.ArgumentParser(description="Measure complete pulses and cursor windows in a Hazard Relay VCD.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--signals", nargs="+", metavar="WIRE", help="wires to measure; default: all")
    parser.add_argument("--between", nargs=2, metavar=("START_NS", "END_NS"), type=int,
                        help="measure high/low duration and changes across this cursor window")
    args = parser.parse_args()
    try:
        print(json.dumps(measure(read_vcd(args.input), args.signals, args.between), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"waveform: {exc}\n")


if __name__ == "__main__":
    main()
