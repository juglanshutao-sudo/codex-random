#!/usr/bin/env python3
"""Hazard Relay — deterministic timing for combinational gate networks."""
import argparse
import graphlib
import heapq
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

OPS = {"BUF", "NOT", "AND", "NAND", "OR", "NOR", "XOR", "XNOR"}
MODES = {"inertial", "transport"}
NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")


class CircuitError(ValueError):
    pass


def check(condition, message):
    if not condition:
        raise CircuitError(message)


def keys(obj, required, optional, where):
    check(isinstance(obj, dict), f"{where} must be an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    check(not missing, f"{where}: missing {', '.join(sorted(missing))}")
    check(not unknown, f"{where}: unknown {', '.join(sorted(unknown))}")


def name_ok(name):
    return isinstance(name, str) and NAME.fullmatch(name) is not None


def bit(value):
    return type(value) is int and value in (0, 1)


def delay_ok(value):
    return type(value) is int and value >= 0


@dataclass(frozen=True)
class Gate:
    out: str
    op: str
    ins: tuple
    delay: int
    mode: str

    def evaluate(self, state):
        values = [state[name] for name in self.ins]
        if self.op in ("BUF", "NOT"):
            value = values[0]
        elif self.op in ("AND", "NAND"):
            value = int(all(values))
        elif self.op in ("OR", "NOR"):
            value = int(any(values))
        else:
            value = sum(values) % 2
        return value ^ int(self.op in ("NOT", "NAND", "NOR", "XNOR"))


@dataclass
class Circuit:
    inputs: dict
    gates: list
    events: dict


def parse(raw):
    keys(raw, ("inputs", "gates", "stimulus"), (), "netlist")
    inputs = raw["inputs"]
    check(isinstance(inputs, dict) and inputs, "inputs must contain initial values")
    for name, value in inputs.items():
        check(name_ok(name) and bit(value), f"invalid input or initial bit: {name}")
    check(isinstance(raw["gates"], list), "gates must be a list")
    gates = {}
    for i, item in enumerate(raw["gates"]):
        keys(item, ("out", "op", "in", "delay"), ("mode",), f"gate {i}")
        out, op, ins = item["out"], item["op"], item["in"]
        mode = item.get("mode", "inertial")
        check(name_ok(out), f"gate {i}: invalid output name")
        check(out not in inputs and out not in gates, f"multiple drivers for {out}")
        check(isinstance(op, str) and op in OPS, f"{out}: unsupported op {op!r}")
        check(isinstance(ins, list) and all(name_ok(n) for n in ins), f"{out}: invalid input list")
        unary = op in ("BUF", "NOT")
        check(len(ins) == 1 if unary else len(ins) >= 2, f"{out}: wrong input count for {op}")
        check(delay_ok(item["delay"]), f"{out}: delay must be a nonnegative integer in ns")
        check(isinstance(mode, str) and mode in MODES, f"{out}: invalid delay mode")
        gates[out] = Gate(out, op, tuple(ins), item["delay"], mode)
    drivers = inputs.keys() | gates.keys()
    sorter = graphlib.TopologicalSorter()
    for out, gate in gates.items():
        unknown = set(gate.ins) - drivers
        check(not unknown, f"{out}: undriven net {', '.join(sorted(unknown))}")
        sorter.add(out, *(n for n in gate.ins if n in gates))
    try:
        order = list(sorter.static_order())
    except graphlib.CycleError as exc:
        raise CircuitError("combinational feedback: " + " -> ".join(exc.args[1])) from exc

    check(isinstance(raw["stimulus"], list), "stimulus must be a list")
    events = {}
    for i, entry in enumerate(raw["stimulus"]):
        keys(entry, ("at", "set"), (), f"stimulus {i}")
        t, updates = entry["at"], entry["set"]
        check(delay_ok(t), f"stimulus {i}: at must be a nonnegative integer in ns")
        check(isinstance(updates, dict) and updates, f"stimulus {i}: set must contain inputs")
        batch = events.setdefault(t, {})
        for name, value in updates.items():
            check(name in inputs and bit(value), f"stimulus {i}: invalid input or bit {name}")
            check(name not in batch or batch[name] == value, f"conflicting assignments to {name} at {t} ns")
            batch[name] = value
    return Circuit(dict(inputs), [gates[n] for n in order], events)


def load(path):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            check(name not in result, f"duplicate JSON key: {name}")
            result[name] = value
        return result
    return parse(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique))


@dataclass
class Trace:
    rows: dict
    end: int


def simulate(circuit):
    gates = circuit.gates  # Increasing indices form a topological order.
    state = dict(circuit.inputs)
    users = defaultdict(set)
    for i, gate in enumerate(gates):
        for name in gate.ins:
            users[name].add(i)
        state[gate.out] = gate.evaluate(state)
    target = [state[g.out] for g in gates]
    generation = [0] * len(gates)
    rows = {0: dict(state)}
    # Heap entry: time, destination, value, driver (-1 for an input), ticket.
    queue = [(t, n, v, -1, 0) for t, edits in circuit.events.items() for n, v in edits.items()]
    heapq.heapify(queue)
    while queue:
        t = queue[0][0]
        dirty = set()
        changes = {}
        while queue and queue[0][0] == t:
            _, name, value, driver, ticket = heapq.heappop(queue)
            if driver >= 0 and gates[driver].mode == "inertial" and ticket != generation[driver]:
                continue
            if state[name] != value:
                state[name] = changes[name] = value
                dirty.update(users[name])

        # Zero-delay fan-in must settle before each consumer samples its inputs.
        ready = list(dirty)
        heapq.heapify(ready)
        while ready:
            i = heapq.heappop(ready)
            gate = gates[i]
            requested = gate.evaluate(state)
            if requested == target[i]:
                continue
            target[i] = requested
            if gate.delay == 0:
                state[gate.out] = changes[gate.out] = requested
                for child in users[gate.out] - dirty:
                    heapq.heappush(ready, child)
                dirty.update(users[gate.out])
            else:
                generation[i] += 1
                if gate.mode == "transport" or requested != state[gate.out]:
                    heapq.heappush(queue, (t + gate.delay, gate.out, requested, i, generation[i]))
        if changes:
            rows.setdefault(t, {}).update(changes)
    return Trace(rows, max(max(rows), max(circuit.events, default=0)))


def render(trace, names, vcd=False):
    ids = {name: f"v{i}" for i, name in enumerate(names)}
    if vcd:
        yield "$version Hazard Relay $end"
        yield "$timescale 1 ns $end"
        yield "$scope module circuit $end"
        for name in names:
            yield f"$var wire 1 {ids[name]} {name} $end"
        yield "$upscope $end"
        yield "$enddefinitions $end"
    else:
        yield "time_ns  changes"
    for time, changes in trace.rows.items():
        visible = sorted(changes.keys() & ids.keys())
        if not visible:
            continue
        if vcd:
            yield f"#{time}"
            if time == 0:
                yield "$dumpvars"
            for name in visible:
                yield f"{changes[name]}{ids[name]}"
            if time == 0:
                yield "$end"
        else:
            yield f"{time:>7}  " + "  ".join(f"{n}={changes[n]}" for n in visible)
    if vcd:
        yield f"#{trace.end + 1}"


def write_vcd(path, trace, names):
    # Keep any existing output intact in case of an encoding or I/O failure.
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="ascii",
                                     delete=False) as out:
        tmp = Path(out.name)
        try:
            for line in render(trace, names, True):
                out.write(line + "\n")
            out.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def configure(circuit, overrides, mode):
    delays = {}
    gate_names = {g.out for g in circuit.gates}
    for pair in overrides:
        name, sep, value = pair.partition("=")
        check(sep and name in gate_names and re.fullmatch(r"[0-9]+", value),
              f"invalid gate delay {pair!r}; expected existing_output=ns")
        check(name not in delays, f"duplicate gate override {name}")
        delays[name] = int(value)
    gates = [replace(g, delay=delays.get(g.out, g.delay), mode=mode or g.mode) for g in circuit.gates]
    return Circuit(circuit.inputs, gates, circuit.events)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("circuit", type=Path, help="JSON netlist and input transitions")
    ap.add_argument("--delay", action="append", default=[], metavar="WIRE=NS", help="override a gate delay")
    ap.add_argument("--model", choices=sorted(MODES), help="override all gate delay modes")
    ap.add_argument("--watch", action="append", metavar="WIRE", help="choose wires for the table and VCD; repeatable")
    ap.add_argument("--vcd", type=Path, help="save a waveform for an external viewer")
    args = ap.parse_args(argv)
    try:
        circuit = configure(load(args.circuit), args.delay, args.model)
        trace = simulate(circuit)
        names = sorted(trace.rows[0]) if args.watch is None else list(dict.fromkeys(args.watch))
        check(all(n in trace.rows[0] for n in names), "unknown watched wire")
        if args.vcd:
            check(not args.vcd.exists() or not os.path.samefile(args.circuit, args.vcd),
                  "VCD output would replace the circuit input")
            write_vcd(args.vcd, trace, names)
        print("\n".join(render(trace, names)))
    except (ValueError, OSError) as exc:
        ap.exit(2, f"hazard: {exc}\n")


if __name__ == "__main__":
    main()
