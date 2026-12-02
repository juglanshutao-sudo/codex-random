"""Check exported reports and recompute saved counterexamples with exact rationals."""
import argparse
import csv
import gzip
import json
import math
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree


def main(out):
    with (out/"measurements.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 780
    keys = {(r['grid'],r['n'],r['precision'],r['k'],r['method']) for r in rows}
    assert len(keys) == len(rows)
    with gzip.open(out/"gram.csv.gz", "rt", newline="") as f:
        count = sum(1 for _ in csv.DictReader(f))
    assert count == sum(int(r["n"])*(int(r["n"])+1)//2 for r in rows if r["status"] == "ok")
    for r in rows:
        if r["method"] != "Householder" and r["status"] == "ok":
            n = int(r["n"])
            assert int(r["projections"]) == n*(n-1)//2*(2 if r["method"] == "CGS2" else 1)
    checked = 0
    for path in sorted(out.glob('witness-n*.json')):
        sample = json.loads(path.read_text())
        a = [[Fraction(x) for x in col] for col in sample['matrix_columns']]
        n = len(a)
        energy = sum(x*x for col in a for x in col)
        for method, record in sample['factors'].items():
            q, r = ([[Fraction(x) for x in c] for c in record[k]] for k in ('Q_columns','R_columns'))
            gram = [[sum(x*y for x,y in zip(ci,cj)) - int(i==j)
                     for i, ci in enumerate(q)] for j,cj in enumerate(q)]
            values = [x for col in gram for x in col]
            residual = sum((x-sum(q[l][i]*r[j][l] for l in range(n)))**2
                           for j,col in enumerate(a) for i,x in enumerate(col))
            independent = dict(orth_max=float(max(map(abs,values))),
                               orth_fro=math.sqrt(sum(x*x for x in values)),
                               rel_residual=math.sqrt(residual/energy))
            for name, actual in independent.items():
                assert math.isclose(record['metrics'][name], actual, rel_tol=2e-14), (path,method,name)
            checked += 1
    assert checked == 12
    ctrl = json.loads((out/'controls.json').read_text())
    assert all(c['orth_max'] == c['rel_residual'] == 0 for c in ctrl['identity'].values())
    assert ctrl['rank_one_mu_zero']['CGS']['status'] == 'zero norm at column 2'
    assert ctrl['rank_one_mu_zero']['Householder']['rel_residual'] == 0
    ElementTree.parse(out/'orthogonality.svg')
    print(f"{len(rows)} rows, {count} Gram entries, {checked} factorizations checked with exact fractions")


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('results'))
    main(parser.parse_args().directory)
