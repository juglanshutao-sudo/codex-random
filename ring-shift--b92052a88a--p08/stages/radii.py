"""Duplicate the injected core seven times as aliases of one synthetic tree."""
import csv
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parents[1]
TARGET = 'CORT-S-190'


def challenge(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with (HERE/'data/injected.csv').open() as src:
        rows = list(csv.DictReader(src))
    base = sorted({r['core'] for r in rows})
    aliases = [f'same-tree-{i}' for i in range(7)]
    with (folder/'radii.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=['core','year','width'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        for name in aliases:
            writer.writerows(dict(r, core=name) for r in rows if r['core']==TARGET)
    with (folder/'trees.csv').open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(('core','tree'))
        writer.writerows((k,k) for k in base)
        writer.writerows((k,TARGET) for k in aliases)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    challenge(ap.parse_args().folder)
