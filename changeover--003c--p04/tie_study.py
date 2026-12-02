"""Replay the 144 registered cases across all setup-blind optimal proposals."""
import argparse
from pathlib import Path
from statistics import median

from cases import random_case
from schedule import indexed, plain_wis, value
from study import save_json, table
from tieaudit import audit


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, witnesses = [], []
    for name, horizon in [('dense',48),('sparse',144)]:
        for seed in range(24):
            for scale in (0,1,3):
                jobs, setup = random_case(seed, horizon=horizon, scale=scale)
                tie = audit(jobs, setup, 10000)
                if not tie['exhaustive']:
                    raise RuntimeError("registered grid exceeded proposal audit budget")
                lo, hi = tie['observed_min']['value'], tie['observed_max']['value']
                base = value(indexed(plain_wis(jobs), setup))
                opt = value(indexed(jobs, setup))
                rows.append(dict(density=name, seed=seed, scale=scale, count=tie['evaluated'],
                                 worst=lo, standard=base, best=hi, exact=opt))
                if hi > base:
                    witnesses.append(dict(density=name, seed=seed, scale=scale, **tie))
    table(out/'tie_values.csv', rows)
    save_json(out/'improved_witnesses.json', witnesses)
    print('strictly improved by trying ties:',len(witnesses),'of',len(rows))
    for name in ('dense','sparse'):
        group = [r for r in rows if r['density']==name and r['scale']==3]
        print(name, 'scale 3 median regret (%)',
              {k:round(100*median(1-r[k]/r['exact'] for r in group),4)
               for k in ('worst','standard','best')})


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    run(parser.parse_args().out)
