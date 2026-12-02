"""Enumerate small signatures, all basis pairs and triples; seeded mixed-grade identities."""
import itertools
import json
import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blade_ledger import operate, oracle_form
from matrix_oracle import ExteriorAction


def calc(op, x, y, metric):
    return operate(op, x, y, metric, False)[0]


def signed_basis(result):
    return next(iter(result.items()), (0, 0))


def check(metric, rng, counts):
    n = len(metric)
    oracle = ExteriorAction(metric)
    size = 1 << n
    blades = [{m: 1} for m in range(size)]
    tables = {}
    for method in ("gp", "wedge"):
        table = []
        for a, b in itertools.product(range(size), repeat=2):
            actual = calc(method, blades[a], blades[b], metric)
            reference = oracle.evaluate(method, oracle_form(blades[a]), oracle_form(blades[b]))
            assert oracle_form(actual) == reference, (metric, method, a, b)
            table.append(signed_basis(actual))
            counts["matrix_basis_pairs"] += 1
        tables[method] = table
    for a in range(size):
        actual = calc("reverse",blades[a],None,metric)
        reference = oracle.evaluate("reverse",oracle_form(blades[a]))
        assert oracle_form(actual) == reference, (metric, a)
        counts["matrix_reversals"] += 1
    for method, table in tables.items():
        for a, b, c in itertools.product(range(size), repeat=3):
            ab, s = table[a*size+b]
            left, t = table[ab*size+c]
            bc, u = table[b*size+c]
            right, v = table[a*size+bc]
            assert (s*t == u*v and (s*t == 0 or left == right)), (metric, method, a, b, c)
            counts["associative_basis_triples"] += 1
    for _ in range(6):
        x, y = [{m:q for m in range(size) if (q := Fraction(rng.randrange(-3,4),rng.randrange(1,8)))}
                for _ in range(2)]
        for method in ("gp","wedge"):
            p = calc(method,x,y,metric)
            assert oracle_form(p) == oracle.evaluate(method,oracle_form(x),oracle_form(y))
            rev = calc("reverse",p,None,metric)
            assert rev == calc(method,calc("reverse",y,None,metric),calc("reverse",x,None,metric),metric)
            counts["rational_product_and_antihomomorphism"] += 1
        assert calc("reverse",calc("reverse",x,None,metric),None,metric) == x
    counts["signatures"] += 1


def main():
    seed = 61309
    rng = random.Random(seed)
    counts = dict.fromkeys(["signatures","matrix_basis_pairs","matrix_reversals",
                            "associative_basis_triples","rational_product_and_antihomomorphism"],0)
    metrics = [x for n in range(4) for x in itertools.product((-1,0,1),repeat=n)]
    metrics.extend([(-1,0,1,0),(1,1,1,1),(-1,-1,-1,-1),(0,0,0,0)])
    for metric in metrics:
        check(metric,rng,counts)
    print(json.dumps({"seed":seed,"coverage":"all ordered signatures n=0..3 plus four n=4",
                      "passed":counts},indent=2))


if __name__ == "__main__":
    main()
