#!/usr/bin/env python3
"""Reproduce coverage and size measurements. All certificate tests use exact arithmetic."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

from propose import propose, evaluate
from replay import decode, number, replay, read_json

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'examples'))
from make_inputs import close_pair, mixed


def numeric_strings(tree):
    if type(tree) is str:
        yield number(tree)
    if type(tree) is list:
        for a in tree:
            yield from numeric_strings(a)
    if type(tree) is dict:
        for a in tree.values():
            yield from numeric_strings(a)


def trial(family, k, bits, data, method):
    system, seeds = decode(data)
    proof = propose(data, bits=bits, form=method)
    verified = replay(data, proof)
    rows = []
    for rec in proof['records']:
        label = rec['label']
        seed, _ = seeds[label]
        residual = max(abs(evaluate(poly, seed)) for poly in system)
        row = dict(family=family,k=k,bits=bits,method=method,label=label,
                   seed_residual=str(residual),residual_lt_1e_8=int(residual<Q(1,10**8)),
                   status=rec['status'],reason=rec.get('reason',''),
                   disjoint=int(label in verified['disjoint_witnesses']),
                   record_bytes=len(json.dumps(rec,separators=(',',':')).encode()),
                   max_num_bits='',max_den_bits='',q='',exact_root_in_box='')
        if rec['status'] == 'certified':
            w = rec['witness']
            vals = list(numeric_strings([w['center'], w['radius'], w['preconditioner'], rec['bounds']]))
            row.update(max_num_bits=max(abs(a.numerator).bit_length() for a in vals),
                       max_den_bits=max(a.denominator.bit_length() for a in vals), q=rec['bounds']['q'])
            if family == 'near':
                root = Q(-1 if label=='left' else 1, 2**k)
                w = rec['witness']
                row['exact_root_in_box'] = int(all(abs(root-number(c)) < number(r)
                                                   for c,r in zip(w['center'],w['radius'])))
                if not row['exact_root_in_box']:
                    raise ValueError('exact reference root outside certified box')
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out', type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for family, generate in [('near',close_pair),('mixed',mixed)]:
        for k in [8,20,40,70]:
            for bits in [8,16,32,64,96,128]:
                for method in ['direct', 'combined']:
                    rows.extend(trial(family,k,bits,generate(k),method))
    for name in ['translated','published','singular','overlap']:
        for method in ['direct', 'combined']:
            rows.extend(trial(name,'',64,read_json(ROOT/'examples'/f'{name}.json'),method))
    neg = read_json(ROOT/'examples'/'singular.json')
    neg['equations'][0].append(['1/1000000000000',0,0])
    for method in ['direct', 'combined']:
        rows.extend(trial('no_real','',64,neg,method))
    with (args.out/'trials.csv').open('w',newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = {}
    for r in rows:
        key = f"{r['family']}/{r['method']}"
        stats = summary.setdefault(key, dict(candidates=0,certified=0,disjoint=0,
                                  max_num_bits=0,max_den_bits=0,max_cert_record_bytes=0))
        stats['candidates'] += 1
        if r['status']=='certified':
            stats['certified'] += 1
            stats['disjoint'] += r['disjoint']
            for k in ['max_num_bits','max_den_bits']:
                stats[k] = max(stats[k], r[k])
            stats['max_cert_record_bytes'] = max(stats['max_cert_record_bytes'],r['record_bytes'])
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
