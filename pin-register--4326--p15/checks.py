"""Read sparse testbench expectations and explain the first disagreement."""
import csv
from circuit import CircuitError


def load_checks(path, names, ticks):
    by_phase = {}
    if path is None:
        return by_phase
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["tick", "phase", "signal", "expected"]:
            raise CircuitError("expectations require header tick,phase,signal,expected")
        for fields in reader:
            line = reader.line_num
            if len(fields) != 4:
                raise CircuitError(f"expect line {line}: expected four fields")
            text, phase, name, bit = fields
            if not text.isascii() or not text.isdecimal() or not 1 <= int(text) <= ticks:
                raise CircuitError(f"expect line {line}: invalid tick {text!r}")
            if phase not in ("before", "after") or name not in names or bit not in ("0","1"):
                raise CircuitError(f"expect line {line}: invalid phase, signal or expected bit")
            bucket = by_phase.setdefault((int(text), phase), {})
            if name in bucket:
                raise CircuitError(f"expect line {line}: repeated observation of {name}")
            bucket[name] = (int(bit), line)
    if not by_phase:
        raise CircuitError("expectations contain no observations")
    return by_phase


def mismatch(net, checks, tick, phase, time, frame, before):
    for name, (expected, line) in checks.get((tick, phase), {}).items():
        actual = frame[name]
        if actual == expected:
            continue
        reason = ""
        if name in net.regs and phase == "after":
            _, d = net.regs[name]
            reason = f"; sampled before-edge {d}={before[d]}"
        elif name in net.gates:
            op, pins = net.gates[name]
            reason = f"; {op}(" + ", ".join(f"{p}={frame[p]}" for p in pins) + ")"
        return (f"expect line {line}: tick {tick} {phase} ({time} ns): "
                f"{name} expected {expected}, got {actual}{reason}")
    return None
