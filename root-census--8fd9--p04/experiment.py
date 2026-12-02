"""Reproduce V0/V1 raw outputs. All construction truth is independent of isolation."""
import argparse
import csv
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

from census import isolate, scan
from polynomial import bit_height, multiply, poly


def product(*groups):
    p = poly([1])
    for factor, m in groups:
        for _ in range(m):
            p = multiply(p, poly(factor))
    return p


def cases():
    for i in range(24):
        u = 4 * i + 1
        for family, factors, expected in [
            ("even", [((-u, 101), 2)], [(F(u, 101), 2)]),
            ("pair", [((-u, 101), 1), ((-u-1, 101), 1)],
             [(F(u, 101), 1), (F(u+1, 101), 1)]),
            ("simple", [((-u, 101), 1)], [(F(u, 101), 1)]),
        ]:
            yield family, str(i), product(*factors), F(0), F(1), expected
    yield "control", "ends", product(((0, 1), 2), ((-1, 1), 3), ((-1, 2), 1)), F(0), F(1), [(F(0), 2), (F(1, 2), 1), (F(1), 3)]
    yield "control", "irrational", product(((-2, 0, 1), 2), ((1, 0, 1), 1)), F(-2), F(2), [("-sqrt2", 2), ("sqrt2", 2)]
    yield "control", "outside", product(((-5, 1), 1), ((1, 0, 1), 2)), F(0), F(1), []
    yield "control", "constant", poly([7]), F(-1), F(2), []


def verify(result, expected, width):
    rows = result["roots"]
    if len(rows) != len(expected) or result["distinct"] != len(expected):
        raise ValueError("certificate count differs from construction truth")
    if result["with_multiplicity"] != sum(mult for _, mult in expected):
        raise ValueError("incorrect total root multiplicity")
    previous_right = None
    for row, (location, mult) in zip(rows, expected):
        lo, hi = F(row["left"]), F(row["right"])
        if not 0 <= hi - lo <= width or row["multiplicity"] != mult:
            raise ValueError("invalid interval width or root multiplicity")
        if previous_right is not None and (lo < previous_right or lo == hi == previous_right):
            raise ValueError("certificates overlap or repeat a root")
        previous_right = hi
        if location == "sqrt2":
            contains = 0 <= lo and lo**2 < 2 <= hi**2
        elif location == "-sqrt2":
            contains = hi <= 0 and hi**2 <= 2 < lo**2
        elif lo == hi:
            contains = location == lo
        else:
            contains = lo < location <= hi
        if not contains:
            raise ValueError(f"interval does not enclose expected root {location}")


def export(folder):
    folder.mkdir(exist_ok=True, parents=True)
    rows = []
    certs = []
    v0 = []
    width = F(1, 1024)
    for family, case, p, a, b, expected in cases():
        exact = isolate(p, a, b, width)
        verify(exact, expected, width)
        certs.append({"family": family, "case": case, "coeffs_desc": list(map(int, reversed(p))),
                      "a": str(a), "b": str(b), "truth": [[str(x), m] for x, m in expected],
                      "width": str(width), **exact})
        for cells in (8, 32, 128):
            grid = scan(p, a, b, cells)
            row = dict(family=family, case=case, degree=len(p)-1, input_bits=bit_height(p),
                       cells=cells, expected=len(expected), scan_found=grid["detected"],
                       missed=len(expected)-grid["detected"], exact_found=exact["distinct"],
                       exact_with_multiplicity=exact["with_multiplicity"])
            row.update({f"scan_{k}": v for k, v in grid["work"].items()})
            row.update({f"exact_{k}": v for k, v in exact["work"].items()})
            rows.append(row)
            if family in ("even", "pair") and case == "0" and cells == 8:
                v0.append({"family": family, "expected": len(expected), **grid})
    with (folder / "benchmark.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for name, items in [("certificates.jsonl", certs), ("v0-scan.jsonl", v0)]:
        (folder / name).write_text("".join(json.dumps(r) + "\n" for r in items))
    for family in ("even", "pair", "simple"):
        for cells in (8, 32, 128):
            xx = [r for r in rows if r["family"] == family and r["cells"] == cells]
            print(f"{family:8} {cells:3} missed {sum(r['missed'] for r in xx)}/{sum(r['expected'] for r in xx)}")
    for name in ("benchmark.csv", "certificates.jsonl", "v0-scan.jsonl"):
        print(hashlib.sha256((folder / name).read_bytes()).hexdigest(), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重新生成全部基准结果")
    parser.add_argument("--out", type=Path, default=Path("results"))
    export(parser.parse_args().out)
