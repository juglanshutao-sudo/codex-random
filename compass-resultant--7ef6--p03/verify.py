"""Check public entry points, registered criteria and all paired V0/V1 records."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check():
    subprocess.run([sys.executable, '-m', 'unittest', '-v', 'test_bearings', 'test_review'], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory)
        cmd = [sys.executable, str(ROOT / 'compass.py'), 'study', '--out', directory]
        summary = json.loads(subprocess.check_output(cmd, text=True))
        assert all(summary['gates'].values())
        for filename in ('grid.csv', 'summary.json', 'trials.csv'):
            assert (out / filename).read_bytes() == (ROOT / 'evidence/v2' / filename).read_bytes(), filename
        with (out / 'trials.csv').open() as f:
            records = {(r['cohort'], r['seed']): r for r in csv.DictReader(f)}
        with (ROOT / 'evidence/v0_trials.csv').open() as f:
            baseline = {(r['cohort'], r['seed']): r for r in csv.DictReader(f)}
        assert records.keys() == baseline.keys() and len(records) == 400
        for key, row in records.items():
            v0 = baseline[key]
            assert math.isclose(float(row['R']), float(v0['R']), abs_tol=1e-12)
            assert (row['decision'] == 'reported') == (v0['reported'] == 'True')
            for field in ('arithmetic_deg', 'circular_deg'):
                d = abs((float(row[field]) - float(v0[field]) + 180) % 360 - 180)
                assert d < 1e-8, (key, field, d)
        subprocess.run([sys.executable, str(ROOT/'compass.py'), 'membership', '--out', directory], check=True, stdout=subprocess.DEVNULL)
        import gzip
        assert (out/'membership_summary.csv').read_bytes() == (ROOT/'evidence/v3/membership_summary.csv').read_bytes()
        name = 'membership_trials.csv.gz'
        assert gzip.decompress((out/name).read_bytes()) == gzip.decompress((ROOT/'evidence/v3'/name).read_bytes())
        print('48,000 post-review fixed and IID trials matched the archived data.')
        print('400 paired V0/V1 trials agree; 124 coverage/error grid cells reproduced; all 4 gates pass.')


if __name__ == '__main__':
    check()
