"""Deterministic generator. Rerun a failed corpus with the printed seed/case."""
import argparse
import random

from alloc import build
from ir import interpret
from machine import execute
from verify import verify


def generator(rng):
    widths = (8, 16, 32, 64)
    args = rng.randrange(1, 8)
    groups = {w: [] for w in widths}
    lines = []
    main_width = rng.choice(widths)
    for i in range(args + rng.randrange(5, 35)):
        w = main_width if rng.random() < 0.75 else rng.choice(widths)
        name = f"%v{i}"
        if i < args:
            body = f"arg {i}"
        elif groups[w] and rng.random() < 0.85:
            op = rng.choice(("add", "sub", "mul", "xor", "and", "or"))
            a = rng.choice(groups[w])
            b = a if rng.random() < 0.15 else rng.choice(groups[w])
            body = f"{op} {a}, {b}"
        else:
            body = f"const {rng.randint(-(1<<70), 1<<70)}"
        lines.append(f"{name}:i{w} = {body}")
        groups[w].append(name)
    result_width = rng.choice([w for w in widths if groups[w]])
    lines.append(f"ret i{result_width} {rng.choice(groups[result_width])}")
    return "\n".join(lines), args


def exercise(seed, count):
    rng = random.Random(seed)
    executions = dual_spills = loads = stores = 0
    for case in range(count):
        text, nargs = generator(rng)
        inputs = [[rng.randint(-(1<<70), 1<<70) for _ in range(nargs)] for _ in range(3)]
        for k in (2, 3, 4, 8):
            try:
                bundle = build(text, k)
                block = verify(bundle)
                homes = bundle["homes"]
                dual_spills += sum(len(set(s.uses())) == 2 and
                                   all(homes[v][2] == "slot" for v in s.uses()) for s in block)
                for row in bundle["target"]["code"]:
                    loads += row[0] == "LD"
                    stores += row[0] == "ST"
                for values in inputs:
                    wanted = interpret(block, values)
                    got, _ = execute(bundle["target"], values)
                    if got != wanted:
                        raise AssertionError(f"{values}: expected {wanted}, got {got}")
                    executions += 1
            except Exception as exc:
                raise RuntimeError(f"seed={seed}, case={case}, K={k}\n{text}") from exc
    print(f"seed={seed} programs={count} verified_images={4*count} differential_runs={executions}")
    print(f"distinct_dual_spill_operations={dual_spills} static_loads={loads} static_stores={stores}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--seed", type=int, default=162026)
    cli.add_argument("--count", type=int, default=250)
    args = cli.parse_args()
    if args.count <= 0:
        cli.error("--count must be positive")
    exercise(args.seed, args.count)
