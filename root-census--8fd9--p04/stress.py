"""Controlled stress families specified in STRESS_DESIGN.md; Python standard library."""
import argparse
import csv
import json
import math
from fractions import Fraction as F
from pathlib import Path

from census import isolate, scan
from experiment import product, verify
from polynomial import bit_height, poly

WIDTH = F(1, 1024)


def stress_cases():
    simple = [(F(1, 3), 1)]
    for m in (1, 2, 3, 4, 5):
        factors = [((-1, 3), 1)] + [((j, 0, 1), 1) for j in range(1, m + 1)]
        yield "degree", m, product(*factors), WIDTH, 32, simple
    for k in (4, 16, 32, 64, 128):
        yield "primitive", k, product(((-1, 3), 1), ((1 << k, 0, 1), 1)), WIDTH, 32, simple
    for k in (0, 16, 64, 128):
        yield "scale", k, poly(c * (1 << k) for c in (1, -6, 9)), WIDTH, 32, [(F(1, 3), 2)]
    for k in (4, 12, 32, 64):
        denominator = 3 * (1 << k)
        numerator = (1 << k) + 1
        p = product(((-1, 3), 1), ((-numerator, denominator), 1))
        yield "gap", k, p, WIDTH, 32, [(F(1, 3), 1), (F(numerator, denominator), 1)]
    for k in (4, 12, 32, 64):
        yield "width", k, poly([-1, 3]), F(1, 1 << k), 32, simple
    for delta, roots in [(-1, [(F(99, 200), 1), (F(101, 200), 1)]),
                         (0, [(F(1, 2), 2)]), (1, [])]:
        yield "perturb", delta, poly([10000 + delta, -40000, 40000]), WIDTH, 32, roots
    for cells in (2, 4):
        yield "grid_zero", cells, poly([0, -1, 4]), WIDTH, cells, [(F(0), 1), (F(1, 4), 1)]
    p = product(*[((-j, 1000), 1) for j in range(1, 6)])
    yield "odd_cluster", 5, p, WIDTH, 32, [(F(j, 1000), 1) for j in range(1, 6)]


def run(folder):
    folder.mkdir(exist_ok=True, parents=True)
    rows = []
    certs = []
    for family, parameter, p, width, cells, truth in stress_cases():
        result = isolate(p, F(0), F(1), width)
        verify(result, truth, width)
        grid = scan(p, F(0), F(1), cells)
        content = math.gcd(*(int(c) for c in p))
        primitive_bits = bit_height([v / content for v in p])
        ends = [F(item[k]) for item in result["roots"] for k in ("left", "right")]
        row = {"family": family, "parameter": parameter, "degree": len(p) - 1,
               "input_bits": bit_height(p), "primitive_bits": primitive_bits,
               "content_bits": content.bit_length(), "width": str(width), "cells": cells,
               "scan_found": grid["detected"], "scan_horner": grid["work"]["horner_steps"],
               "expected_distinct": len(truth), "expected_total": sum(m for _, m in truth),
               "exact_found": result["distinct"], "endpoint_bits": bit_height(ends),
               **result["work"]}
        rows.append(row)
        certs.append({"family": family, "case": str(parameter), "coeffs_desc": list(map(int, reversed(p))),
                      "a": "0", "b": "1", "width": str(width), "truth": [[str(x), m] for x, m in truth],
                      **result})
    with (folder / "stress.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    with (folder / "stress-certificates.jsonl").open("w") as out:
        for item in certs:
            print(json.dumps(item), file=out)
    return rows, certs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成 V3 压力实验及证书")
    parser.add_argument("--out", type=Path, default=Path("results"))
    rows, certs = run(parser.parse_args().out)
    print(f"{len(rows)} cases, {sum(i['distinct'] for i in certs)} root locations")
