"""Exhaustive width oracle and bytecode-vs-source execution experiment."""
import argparse
import csv
from itertools import accumulate, product
from io import StringIO
from pathlib import Path
import random

from assembler import assemble
from machine import decode, execute


JUMPS = ("jmp", "jz", "jnz")
SEED = 73123
PADS = (1, 4, 62, 63, 64, 124, 125, 126, 127, 128, 129, 130, 255)
HERE = Path(__file__).resolve().parent


def make_case(i):
    rng = random.Random(SEED + i)
    if i % 2 == 0:
        # A changing loop counter, a skipped body, and an early exit.
        sign = rng.choice((-1, 1))
        count = rng.randrange(0, 8)
        prefix = [("set", sign * count), ("out", None), ("jz", 10), ("jmp", 5),
                  (".pad", rng.choice(PADS)), ("add", -sign), ("jnz", 1), ("jz", 10),
                  (".pad", rng.choice(PADS)), ("set", -99), ("halt", None)]
        return "loop", prefix
    # Include arbitrary crossing and self edges, with terminating and cyclic paths.
    ops = []
    for j in range(12):
        if j % 2:
            ops.append((".pad", rng.choice(PADS)))
        else:
            ops.append((rng.choice(JUMPS), rng.randrange(13)))
    return "graph", ops + [("halt", None)]


def source_for(ops):
    lines = []
    for i, (name, arg) in enumerate(ops):
        argument = f" L{arg}" if name in JUMPS else (f" {arg}" if arg is not None else "")
        lines.append(f"L{i}: {name}{argument}")
    return "\n".join(lines)


def smallest(ops):
    jumps = [i for i, (name, _) in enumerate(ops) if name in JUMPS]
    best = None
    for widths in product((2, 3), repeat=len(jumps)):
        sizes = [(value if name == ".pad" else 2 if name in ("set", "add") else 1)
                 for name, value in ops]
        for i, width in zip(jumps, widths):
            sizes[i] = width
        addresses = list(accumulate(sizes, initial=0))
        valid = True
        for i, width in zip(jumps, widths):
            distance = addresses[ops[i][1]] - addresses[i + 1]
            lower = -(1 << (8 * (width - 1) - 1))
            valid &= lower <= distance <= -lower - 1
        if valid and (best is None or addresses[-1] < best):
            best = addresses[-1]
    return best


def logical_program(ops):
    # Expand executable pad bytes and resolve labels to instruction ORDINALS.
    indices = list(accumulate((arg if name == ".pad" else 1 for name, arg in ops), initial=0))
    sequence = []
    for name, arg in ops:
        if name == ".pad":
            sequence.extend([("nop", None)] * arg)
        else:
            sequence.append((name, indices[arg] if name in JUMPS else arg))
    return sequence


def reference_run(program):
    pc = acc = 0
    output, path = [], []
    for _ in range(10000):
        name, arg = program[pc]
        path.append((pc, acc))
        if name == "halt":
            return path, output, acc
        if name == "set":
            acc = arg
        if name == "add":
            acc += arg
        if name == "out":
            output.append(acc)
        taken = {"jmp": True, "jz": acc == 0, "jnz": acc != 0}
        pc = arg if taken.get(name, False) else pc + 1
    raise AssertionError("loop generator produced a non-terminating fixture")


def inspect(i):
    family, ops = make_case(i)
    source = source_for(ops)
    oracle = logical_program(ops)
    short = assemble(source)
    baseline = assemble(source, all_long=True)
    minimum = smallest(ops)
    if len(short.code) != minimum:
        raise AssertionError(f"case {i}: {len(short.code)} bytes, optimum {minimum}")
    outcome = None
    if family == "loop":
        outcome = reference_run(oracle)
    for image in (short, baseline):
        instructions = decode(image.code)
        index = {ins.pc: n for n, ins in enumerate(instructions)}
        decoded = [(ins.name, index[ins.target] if ins.target is not None else ins.operand)
                   for ins in instructions]
        if decoded != oracle:
            raise AssertionError(f"case {i}: decoded logical instruction or target differs")
        if outcome is not None:
            result = execute(image.code)
            visited = [(index[s.pc], s.before) for s in result.trace]
            if (visited, result.output, result.acc) != outcome:
                raise AssertionError(f"case {i}: source/bytecode execution differs")
    return dict(case=i, seed=SEED + i, family=family, bytes=len(short.code),
                optimal=minimum, all_long=len(baseline.code), rounds=len(short.rounds),
                steps=len(outcome[0]) if outcome else "", vectors=2 ** sum(n in JUMPS for n, _ in ops))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--record", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--case", type=int, dest="case_id", metavar="N")
    args = parser.parse_args()
    if args.case_id is not None:
        print(source_for(make_case(args.case_id)[1]))
        return
    rows = [inspect(i) for i in range(256)]
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buffer.getvalue()
    path = HERE / "evidence/cases.csv"
    if args.record:
        path.write_text(data, encoding="utf-8")
    if args.check and path.read_text(encoding="utf-8") != data:
        raise SystemExit("stored evidence differs")
    for family in ("loop", "graph"):
        subset = [r for r in rows if r["family"] == family]
        print(f"{family}: {len(subset)} cases, {sum(r['vectors'] for r in subset)} width vectors, "
              f"{sum(r['bytes'] for r in subset)} relaxed / {sum(r['all_long'] for r in subset)} long bytes, "
              f"max {max(r['rounds'] for r in subset)} rounds")
    print(f"{sum(r['steps'] or 0 for r in rows)} reference steps compared per encoding")


if __name__ == "__main__":
    main()
