"""Compile a one-bit synchronous netlist; evaluate its two settled phases."""
from dataclasses import dataclass
from graphlib import TopologicalSorter, CycleError
import re

IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
ARITY = {"buf": 1, "not": 1, "and": 2, "or": 2, "xor": 2, "mux": 3}
RESERVED = {"clk", "tick", "phase", "time_ns"}
BITS = {"0": 0, "1": 1}


class CircuitError(ValueError):
    pass


@dataclass
class Circuit:
    inputs: list
    regs: dict
    gates: dict
    order: tuple

    @property
    def names(self):
        return sorted([*self.inputs, *self.regs, *self.gates])

    def settle(self, inputs, state):
        values = BITS | inputs | state
        for name in self.order:
            op, args = self.gates[name]
            a, *rest = [values[pin] for pin in args]
            if op == "not":
                value = 1 - a
            elif op == "and":
                value = a & rest[0]
            elif op == "or":
                value = a | rest[0]
            elif op == "xor":
                value = a ^ rest[0]
            elif op == "mux":
                value = rest[a]
            else:
                value = a
            values[name] = value
        return values

    def phases(self, frames):
        state = {q: initial for q, (initial, _) in self.regs.items()}
        for tick, inputs in enumerate(frames, 1):
            before = self.settle(inputs, state)
            yield tick, "before", 10 * (tick - 1), before
            state = {q: before[d] for q, (_, d) in self.regs.items()}
            yield tick, "after", 10 * (tick - 1) + 5, self.settle(inputs, state)


def compile_net(source):
    lines, inputs, regs, gates = {}, [], {}, {}
    for line, raw in enumerate(source.splitlines(), 1):
        words = raw.partition("#")[0].split()
        if not words:
            continue
        if len(words) < 2:
            raise CircuitError(f"line {line}: incomplete declaration")
        kind, name, *args = words
        if not IDENT.fullmatch(name) or name in RESERVED:
            raise CircuitError(f"line {line}: invalid or reserved name {name!r}")
        if name in lines:
            raise CircuitError(f"line {line}: duplicate {name}, first on line {lines[name]}")
        lines[name] = line
        if kind == "input" and not args:
            inputs.append(name)
        elif kind == "reg" and len(args) == 2 and args[0] in BITS:
            regs[name] = (BITS[args[0]], args[1])
        elif kind == "gate" and args and ARITY.get(args[0]) == len(args) - 1:
            gates[name] = (args[0], args[1:])
        else:
            raise CircuitError(f"line {line}: invalid {kind} declaration for {name}")
    if not lines:
        raise CircuitError("empty netlist")
    sources = {q: [d] for q, (_, d) in regs.items()}
    sources.update({name: pins for name, (_, pins) in gates.items()})
    for name, pins in sources.items():
        for pin in pins:
            if pin not in lines and pin not in BITS:
                raise CircuitError(f"line {lines[name]}: {name} uses undeclared {pin!r}")
    graph = {name: [pin for pin in pins if pin in gates] for name, (_, pins) in gates.items()}
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        # graphlib's witness follows producer -> consumer, including the closing edge.
        cycle = " -> ".join(f"{n}(line {lines[n]})" for n in exc.args[1])
        raise CircuitError(f"combinational cycle: {cycle}") from None
    return Circuit(inputs, regs, gates, order)


def validate_frames(frames, inputs):
    if not isinstance(frames, list) or not frames:
        raise CircuitError("stimulus must be a nonempty JSON array of input frames")
    keys = set(inputs)
    for tick, frame in enumerate(frames, 1):
        if not isinstance(frame, dict) or set(frame) != keys:
            raise CircuitError(f"tick {tick}: expected input keys {sorted(keys)}")
        for name, value in frame.items():
            if type(value) is not int or value not in (0, 1):
                raise CircuitError(f"tick {tick}: {name} requires integer 0 or 1")
    return frames
