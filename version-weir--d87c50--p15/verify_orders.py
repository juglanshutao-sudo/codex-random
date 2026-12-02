"""Enumerate finite schedules and independently replay programs with a serial store."""
import csv
from itertools import combinations, permutations
import operator
from pathlib import Path
import sys

from scenario import load
from weir import analyze


def read_case(name):
    with (Path(__file__).parent / "examples" / (name + ".json")).open("rb") as stream:
        return load(stream)


def signature(run):
    committed = run["observations"]
    reads = {n: [] for n in committed}
    for event in run["trace"]:
        if "read" in event and event["tx"] in reads:
            reads[event["tx"]].append((event["read"], event["writer"], event["value"]))
    writers = {k: [v["writer"] for v in chain[1:]] for k, chain in run["versions"].items()}
    return (reads, writers)


def serial_oracle(case, order):
    """A single mutable store with writer identities. Each program runs to completion."""
    cells = {k: (None, value) for k, value in case["initial"].items()}
    reads = {n: [] for n in order}
    history = {k: [] for k in cells}
    observations = {n: [] for n in order}
    for name in order:
        regs = {}
        touched = set()
        for op in case["transactions"][name]:
            if "read" in op:
                key = op["read"]
                writer, value = cells[key]
                reads[name].append((key, writer, value))
                regs[op["as"]] = value
                observations[name].append(["read", key, value])
            else:
                key = op["write"]
                take = True
                if "when" in op:
                    reg, cmp, rhs = op["when"]
                    compare = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
                               ">": operator.gt, "<=": operator.le, ">=": operator.ge}
                    take = compare[cmp](regs[reg], rhs)
                value = op["value"] if "value" in op else regs[op["from"]]
                observations[name].append(["write", key, value if take else None])
                if take:
                    cells[key] = (name, value)
                    touched.add(key)
        for key in touched:
            history[key].append(name)
    return (reads, history), observations, {k: value for k, (_, value) in cells.items()}


def check_orders(case):
    run = analyze(case)
    actual = signature(run)
    exact, values = [], []
    for order in permutations(sorted(run["observations"])):
        provenance, observed, final = serial_oracle(case, order)
        if provenance == actual:
            exact.append(list(order))
        if observed == run["observations"] and final == run["final"]:
            values.append(list(order))
    assert exact == run["version_order"]["compatible_serial_orders"]
    assert values == run["matching_serial_orders"]
    assert bool(exact) != bool(run["version_order"]["cycle"])
    return run


def schedules(case):
    names = list(case["transactions"])
    first_length = len(case["transactions"][names[0]]) + 2
    n = first_length + len(case["transactions"][names[1]]) + 2
    for first_slots in combinations(range(n), first_length):
        first_positions = set(first_slots)
        actions = {name: iter(["begin"] + ["next"] * len(case["transactions"][name]) + ["commit"])
                   for name in names}
        events = []
        for i in range(n):
            name = names[0] if i in first_positions else names[1]
            events.append([name, next(actions[name])])
        yield events


def census():
    for name in ("on-call", "same-value", "unconditional", "contested"):
        case = read_case("on-call" if name == "unconditional" else name)
        if name == "unconditional":
            for prog in case["transactions"].values():
                del prog[1]["when"]
        for events in schedules(case):
            case["schedule"] = events
            run = check_orders(case)
            yield [name, "/".join(n for n, _ in events), len(run["serial"]),
                   sum(s["matches_final"] for s in run["serial"]),
                   len(run["matching_serial_orders"]),
                   len(run["version_order"]["compatible_serial_orders"]),
                   len(run["version_order"]["cycle"])]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "schedule", "orders", "matches_final", "matches_values",
                     "matches_versions", "cycle_length"])
    writer.writerows(census())
