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


def seasonal_checks():
    hand = [ROOT / 'data/seasonal/A.rlrdata', ROOT / 'data/seasonal/B.rlrdata',
            '--start', '2000-01', '--end', '2001-12']
    for basis, count, counts, expected in [
            ('all', 23, [2]*5 + [1] + [2]*6, [6094.782609, 6105.217391]),
            ('longest', 17, [2]*5 + [1]*7, [6135.294118, 6064.705882])]:
        ordinary = load(*hand, '--basis', basis)
        equal = load(*hand, '--basis', basis, '--weighting', 'calendar-months')
        profile = ordinary['candidate_coverage'][basis]
        assert (profile['status'], list(profile['sample_counts'].values())) == ('unequal_counts', counts)
        assert ordinary['baseline_months'] == equal['baseline_months'] == count
        assert equal['status'] == 'ok'
        assert [ordinary['stations'][s]['baseline_mean_mm'] for s in 'AB'] == expected
        for station in 'AB':
            assert equal['stations'][station]['baseline_mean_mm'] == 6100
        assert equal['calendar'][0]['stations']['A']['anomaly_mm'] == 120
        # A valid single-station June is retained even when its partner was interpolated.
        gap = equal['calendar'][17]
        assert not gap['common'] and gap['stations']['A']['anomaly_mm'] == 120
        assert gap['stations']['B']['anomaly_mm'] is None
    season_csv = run(*hand, '--basis', 'all', '--weighting', 'calendar-months', '--format', 'csv')
    assert season_csv == (ROOT/'demo/season-balanced.csv').read_text()
    missing = load('--demo', '--basis', 'longest', '--weighting', 'calendar-months')
    assert missing['status'] == 'incomplete_calendar_cycle'
    assert missing['candidate_coverage']['longest']['missing_calendar_months'] == ['12']
    assert missing['common_months'] == 33 and missing['baseline_months'] == 11
    assert all(s['baseline_mean_mm'] is None for s in missing['stations'].values())
    assert all(s['anomaly_mm'] is None for m in missing['calendar'] for s in m['stations'].values())
    assert missing['stations']['10']['seasonal_comparison']['observation_mean_mm'] == 7024.090909
    assert missing['stations']['10']['seasonal_comparison']['calendar_month_mean_mm']['12'] is None
    recovery = load('--demo','--basis','all','--weighting','calendar-months')
    assert [s['baseline_mean_mm'] for s in recovery['stations'].values()] == [7029.222222, 7002.229167]
    empty = load('--demo','--start','1800-01','--end','1800-02','--basis','all','--weighting','calendar-months')
    assert empty['status'] == 'no_common_months' and empty['candidate_coverage']['all']['status'] == 'empty'
    balanced = load(*hand,'--basis','all','--allow-interpolated','--weighting','calendar-months')
    assert balanced['candidate_coverage']['all']['status'] == 'equal_counts'
    assert all(s['seasonal_comparison']['equal_minus_observation_mm'] == 0 for s in balanced['stations'].values())
    for stage in ('v2','v3'):
        output = subprocess.check_output([sys.executable, ROOT/'evidence/seasonal-check.py', '--stage', stage])
        assert output == (ROOT/f'evidence/{stage}-seasonal.jsonl').read_bytes()
    print('PASS review counterexample under both weighting rules, missing December, empty cycle, '
          'complete cycle, real-data recovery and frozen V2/V3 results')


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
    seasonal_checks()


if __name__ == '__main__':
    main()
