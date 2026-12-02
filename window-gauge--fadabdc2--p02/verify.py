"""Validate stored evidence and replay a seeded experiment slice independently."""
import csv
from hashlib import sha256
import json
from math import isclose, ceil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(*args, **kwargs):
    return subprocess.run([sys.executable, '-B', *args], cwd=ROOT, check=True, **kwargs)


def main():
    run('-m', 'unittest', 'discover', '-v')
    evidence = ROOT/'evidence'
    study = evidence/'study'
    replay = run('run.py', 'replay', 'examples/step.csv', '--widths', '19,37,64', '--every', '7',
                 '--pane', '16', '--budget', '4', '--seed', '5', capture_output=True)
    assert replay.stdout == (evidence/'replay.csv').read_bytes()
    assert run('spike.py', capture_output=True).stdout == (evidence/'v0.csv').read_bytes()
    with (study/'metrics.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4*24*3*3*3*2
    assert sum(int(r['n']) for r in rows) == 515808
    assert sum(int(r['missing']) for r in rows) == 0
    assert all(int(r['n']) == (2 if r['boundary'] == 'aligned' else 197) for r in rows)
    with (study/'resources.csv').open() as f:
        resources = list(csv.DictReader(f))
    assert len(resources) == 4*24*3*3
    assert all(0 < int(r['peak_records']) <= 17*int(r['budget']) for r in resources)
    summary = json.loads((study/'summary.json').read_text())
    means = []
    for method in ('stratified', 'pooled'):
        match = [r for r in rows if r['budget']=='8' and r['method']==method
                 and r['workload'] in ('sawtooth', 'switch37')]
        means.append(sum(float(r['error_sum']) for r in match) / sum(int(r['n']) for r in match))
    assert isclose(means[0]/means[1], summary['primary']['ratio'], rel_tol=1e-12)

    # Fresh run, exact row comparison against the saved tables for one paired seed.
    with TemporaryDirectory() as tmp:
        run('run.py', 'study', '--out', tmp, '--seeds', '1', '--budgets', '8')
        for source in ('metrics.csv', 'resources.csv'):
            with (study/source).open() as f, (Path(tmp)/source).open() as new:
                originals = [row for row in csv.DictReader(f) if row['seed']=='0' and row['budget']=='8']
                assert list(csv.DictReader(new)) == originals, source
    run('verify_resonance.py')
    print('Verified 515808 scored quantiles, state caps, primary ratio, V0 and external replay.')
    for f in sorted(study.iterdir()):
        print(f'{sha256(f.read_bytes()).hexdigest()}  {f.name}')


if __name__ == '__main__':
    main()
