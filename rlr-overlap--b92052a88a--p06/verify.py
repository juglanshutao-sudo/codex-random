"""End-to-end acceptance checks. Run from any directory with Python 3.10+."""
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
CLI = ROOT / 'overlap.py'
A, B = [ROOT / 'data' / 'hand' / f'{letter}.rlrdata' for letter in 'AB']
SPAN = ['--start', '1999-11', '--end', '2000-03']


def run(*args, bad=False):
    result = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                            capture_output=True, text=True)
    assert result.returncode == (2 if bad else 0), (args, result.stderr)
    if bad:
        assert 'Traceback' not in result.stderr
        return result.stderr
    return result.stdout


def load(*args):
    return json.loads(run(*args))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = json.loads((ROOT / 'data/sources.json').read_text())
    for station, item in sources['stations'].items():
        assert digest(ROOT / f'data/{station}.rlrdata') == item['excerpt_sha256']
    output = subprocess.check_output([sys.executable, ROOT / 'evidence/probe.py'])
    assert json.loads(output) == json.loads((ROOT / 'evidence/probe-output.json').read_text())
    print('PASS source excerpt hashes and independent V0 run')
    strict = run('--demo', '--basis', 'longest')
    assert strict == (ROOT / 'demo/strict.json').read_text()
    real = json.loads(strict)
    assert (real['common_months'], real['longest']) == (
        33, {'start': '1976-01', 'end': '1976-11', 'months': 11})
    inclusive = run('--demo', '--basis', 'all', '--allow-interpolated', '--format', 'csv')
    assert inclusive == (ROOT / 'demo/inclusive.csv').read_text()
    rows = list(csv.DictReader(io.StringIO(inclusive)))
    assert len(rows) == 96 and all(r['baseline'] == '1' for r in rows)
    print('PASS real strict 33/48; inclusive 48/48; both saved reports reproduced')
    pair = [A, B, *SPAN]
    strict = load(*pair, '--basis', 'longest')
    assert strict == load(B, A, *SPAN, '--basis', 'longest')
    assert strict['longest'] == {'start': '1999-11', 'end': '1999-12', 'months': 2}
    assert strict['stations']['A']['baseline_mean_mm'] == 115
    assert [r['stations']['B']['anomaly_mm'] for r in strict['calendar']] == [-10, 10, 30, None, 70]
    assert strict['calendar'][2]['stations']['A']['excluded_by'] == ['attention', 'mtl']
    for switch, remaining in [('--allow-attention', 'mtl'), ('--allow-mtl', 'attention')]:
        report = load(*pair, '--basis', 'longest', switch)
        assert report['calendar'][2]['stations']['A']['excluded_by'] == [remaining]
    loose = load(*pair, '--basis', 'all', '--allow-attention', '--allow-mtl', '--allow-interpolated')
    assert loose['longest']['months'] == 5 and loose['stations']['B']['baseline_mean_mm'] == 740
    assert loose['calendar'][2]['stations']['A']['anomaly_mm'] == 0
    all_months = load(*pair, '--basis', 'all')
    assert all_months['baseline_months'] == 3 and all_months['stations']['A']['baseline_sum_mm'] == 380
    print('PASS hand-calculated policies, separate 011 bits, 99, station order, cross-year continuity')
    empty = load(A, B, '--start', '1900-01', '--end', '1900-01', '--basis', 'longest')
    assert empty['status'] == 'no_common_months' and empty['longest'] is None
    assert empty['calendar'][0]['stations']['A']['anomaly_mm'] is None
    assert empty['stations']['B']['reasons']['absent'] == 1
    with TemporaryDirectory() as directory:
        base = Path(directory)
        changed = base/'A.rlrdata'
        changed.write_text('\n'.join(';'.join([d, str(int(l) + 6000), days, flag])
                                     for d,l,days,flag in
                                     [row.split(';') for row in A.read_text().splitlines()]))
        shifted = load(changed, B, *SPAN, '--basis', 'longest')
        assert shifted['stations']['A']['baseline_mean_mm'] == 6115
        for original, shift in zip(strict['calendar'], shifted['calendar']):
            assert original['stations']['A']['anomaly_mm'] == shift['stations']['A']['anomaly_mm']
        # Two equally long runs around a missing-value marker. Earliest wins.
        changed.write_text(A.read_text().replace('130; 0;011', '-99999; 0;000'))
        tie = load(changed, B, *SPAN, '--basis', 'longest', '--allow-interpolated')
        assert [r['months'] for r in tie['common_runs']] == [2, 2]
        assert tie['longest']['start'] == '1999-11'
        assert tie['calendar'][2]['stations']['A']['excluded_by'] == ['missing_value']
        # A third station with an undocumented QC bit and a genuine missing day.
        third = base/'C.rlrdata'
        third.write_text('1999.8750;6200;1;000\n1999.9583;6210;0;002\n')
        third_report = load(A, B, third, *SPAN, '--basis', 'all', '--max-missing-days', '1')
        assert third_report['common_months'] == 1
        assert third_report['stations']['C']['reasons']['unknown_flag'] == 1
        assert third_report['stations']['C']['reasons']['absent'] == 3
        assert load(A,B,third,*SPAN,'--basis','all')['stations']['C']['reasons']['missing_days'] == 1
        saved = base/'report.json'
        run('--demo', '--basis', 'longest', '--output', saved)
        assert json.loads(saved.read_text()) == real
        for text, message in [('2000.5000;5;0;000','midpoint'), ('2000.1250;5;30;000','missing days'),
                              ('2000.1250;5;0;008','octal'), (A.read_text()*2,'duplicate month')]:
            third.write_text(text)
            assert message in run(A,B,third,*SPAN,'--basis','all','--output',saved,bad=True)
            assert json.loads(saved.read_text()) == real
        assert 'different' in run(A,B,*SPAN,'--basis','all','--output',A,bad=True)
    print('PASS datum-offset invariance, no overlap, ties, holes, third station, invalid rows and safe saves')


if __name__ == '__main__':
    main()
