"""Compare both lowering policies on identical blocks, budgets and inputs."""
import argparse
from collections import Counter
import random

from alloc import build
from fuzz import generator
from ir import interpret
from machine import execute, pressure
from verify import verify


def compare(seed, count):
    rng = random.Random(seed)
    budgets = (2, 3, 4, 8)
    totals = {k: Counter() for k in budgets}
    for case in range(count):
        source, argc = generator(rng)
        args = [[rng.randint(-(1<<70), 1<<70) for _ in range(argc)] for _ in range(3)]
        for k in budgets:
            base = build(source, k)
            reuse = build(source, k, reuse_reloads=True)
            block = verify(base)
            verify(reuse)
            a, b = (pressure(x["target"]) for x in (base, reuse))
            if base["homes"] != reuse["homes"] or a["stores"] != b["stores"] or a["loads"] < b["loads"]:
                raise ValueError(f"unexpected memory change: seed {seed}, case {case}, K {k}")
            for vector in args:
                expected = interpret(block, vector)
                for image in (base["target"], reuse["target"]):
                    if execute(image, vector)[0] != expected:
                        raise ValueError(f"wrong return: seed {seed}, case {case}, K {k}, inputs {vector}")
            totals[k].update({"base_ld":a["loads"], "reuse_ld":b["loads"], "stores":a["stores"],
                              "improved": int(a["loads"] > b["loads"]),
                              "base_pc":a["instructions"], "reuse_pc":b["instructions"]})
    print(f"seed {seed}; {count} blocks; {2*count*len(budgets)} validated images; "
          f"{6*count*len(budgets)} target executions versus SSA")
    print(" K   base_LD  reuse_LD  ST_each   base_PC  reuse_PC  improved/programs")
    for k, v in totals.items():
        print(f"{k:2} {v['base_ld']:9} {v['reuse_ld']:9} {v['stores']:8} "
              f"{v['base_pc']:9} {v['reuse_pc']:9} {v['improved']:6}/{count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=162026)
    parser.add_argument("--count", type=int, default=250)
    opt = parser.parse_args()
    if opt.count <= 0:
        parser.error("count must be positive")
    compare(opt.seed, opt.count)
