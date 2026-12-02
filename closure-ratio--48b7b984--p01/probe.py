"""Exhaustive V0. The integer design is deterministic; this module stands alone."""
import argparse
import csv
from fractions import Fraction
from itertools import combinations
from math import log, sqrt
from pathlib import Path
from statistics import variance


def design(k):
    base = [(2, 5, 3), (3, 3, 4), (4, 2, 4)]
    return [row + (d,) for d in (2, k) for row in base]


def relation(rows, count):
    points = [(Fraction(row[0], sum(row[:count])), Fraction(row[1], sum(row[:count])))
              for row in rows]
    xs, ys = zip(*points)
    vx, vy = variance(xs), variance(ys)
    if not vx or not vy:
        return None
    # Centered Gram matrix computed in rational arithmetic.
    n = len(xs)
    cov = (sum(x*y for x, y in points) - sum(xs)*sum(ys)/n) / (n - 1)
    return float(cov) / sqrt(float(vx * vy))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    scaled = [Fraction(x) for x in ('.25', '2', '10', '.5', '5', '20')]
    with (out / 'sweep.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['k','full_r','without_D_r','vlr_direct','max_vlr_error','max_scaled_pearson_error'])
        passed = []
        errors = []
        for k in range(2,161):
            rows = design(k)
            full, kept = relation(rows, 4), relation(rows, 3)
            alt = [tuple(x*f for x in row) for f, row in zip(scaled,rows)]
            direct = variance([log(a)-log(b) for a,b,*_ in rows])
            drift = []
            for table in (rows,alt):
                for keep in ((0,1,2,3),(0,1,2),(0,1,3),(0,1)):
                    shares = [(row[0]/sum(row[i] for i in keep),row[1]/sum(row[i] for i in keep)) for row in table]
                    drift.append(abs(variance([log(a/b) for a,b in shares])-direct))
            err = max(abs(relation(alt,i)-r) for i,r in ((4,full),(3,kept)))
            writer.writerow([k,full,kept,direct,max(drift),err])
            errors.extend([err,max(drift)])
            if full >= .5 and kept <= -.5:
                passed.append(k)
    found = []
    rows = design(160)
    with (out / 'subsets.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['row_ids','n','distinct_retained_points','full_r','without_D_r','eligible_witness'])
        for n in range(2,7):
            for ix in combinations(range(6),n):
                sub = [rows[i] for i in ix]
                rf, rk = relation(sub,4),relation(sub,3)
                distinct = len({(r[0],r[1]) for r in sub})
                ok = distinct>=3 and rf is not None and rk is not None and .5<=rf<.999999 and -.999999<rk<=-.5
                writer.writerow([' '.join(str(i+1) for i in ix),n,distinct,rf,rk,ok])
                if ok:
                    found.append(ix)
    print(f'grid=159 first_strong_k={min(passed) if passed else None} qualifying_k={len(passed)}')
    print(f'control_full={relation(design(2),4):.9f} control_kept={relation(design(2),3):.9f}')
    print(f'max_numerical_error={max(errors):.4g} witness_rows={tuple(i+1 for i in found[0]) if found else None}')
    return bool(passed and found and len(found[0])==3 and max(errors)<=1e-12 and relation(design(2),4)<0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    raise SystemExit(0 if run(parser.parse_args().out) else 1)
