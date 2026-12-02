"""Rebuild bundled observations. The free ICC profiles package is optional."""
import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ['group', 'patch', 'k', 'lstar']


def write(name, rows):
    with (ROOT / name).open('w', newline='') as stream:
        out = csv.writer(stream, lineterminator='\n')
        out.writerow(FIELDS)
        out.writerows(rows)


def simulated(prefix, count, shift=0):
    rows = []
    for i in range(count):
        rng = random.Random(f'9420:{prefix}:{i}')
        white, solid, bend = rng.uniform(-1, 1), rng.uniform(-2, 2), rng.uniform(-2, 2)
        for k in range(0, 101, 5):
            x = k / 100
            base = 95 - 79 * x - 8 * math.sin(math.pi * x)
            measured = base + (1-x)*white + x*solid + (shift+bend)*math.sin(math.pi*x) + rng.gauss(0, .55)
            rows.append([f'{prefix}-{i+1}', f'K{k}', k, round(measured, 3)])
    return rows


def fogra(directory):
    rows, metadata = [], {}
    for number in (28, 29, 30, 39, 40):
        name = f'FOGRA{number}L'
        source = directory / (name + '.ti3')
        content = source.read_bytes()
        lines = content.decode('ascii').splitlines()
        labels = lines[lines.index('BEGIN_DATA_FORMAT')+1].split()
        subset = []
        for line in lines[lines.index('BEGIN_DATA')+1:lines.index('END_DATA')]:
            data = dict(zip(labels, line.split()))
            if all(float(data[ch]) == 0 for ch in ['CMYK_C','CMYK_M','CMYK_Y']):
                subset.append([name, data['SAMPLE_ID'], data['CMYK_K'], data['LAB_L']])
        metadata[name] = {'sha256':hashlib.sha256(content).hexdigest(), 'rows':len(subset)}
        for field in ['ORIGINATOR','PRINT_CONDITIONS','INSTRUMENTATION','CREATED']:
            metadata[name][field] = next(s.split('"')[1] for s in lines if s.startswith(field))
        rows.extend(subset)
    write('fogra-train.csv', [r for r in rows if r[0] != 'FOGRA39L'])
    write('fogra-holdout.csv', [r for r in rows if r[0] == 'FOGRA39L'])
    (ROOT/'fogra-sources.json').write_text(json.dumps(metadata, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--icc-dir', type=Path)
    args = parser.parse_args()
    for filename, prefix, count, shift in [('train','sheet',6,0),('holdout','proof',3,0),
                                           ('feedback','changed',2,6),('new-stock','repeat',3,6)]:
        write(filename+'.csv', simulated(prefix,count,shift))
    if args.icc_dir:
        fogra(args.icc_dir)
