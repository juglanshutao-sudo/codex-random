"""Export, reopen and verify a multi-channel daily handoff from the bundled observations."""
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
START, END = '2024-04-30T23:59:30Z', '2024-05-01T00:03:30Z'


def from_iso(text):
    return int(datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()) * 10**9


def check_sample_oracle(rows):
    # Independent, sample-by-sample 20 Hz coverage from the libmseed decode transcript.
    # These observed seconds have no leap insertion and all oracle bounds are integral ns.
    intervals = {}
    for line in (ROOT/'evidence/v0/libmseed.txt').read_text().splitlines():
        m = re.fullmatch(r'(\S+) start_unix_ns=(\d+) rate=20 samples=(\d+) decoded_equal=yes', line)
        if m:
            sid, start, count = m.groups()
            start = int(start)
            intervals.setdefault(sid, []).extend((start + i * 50000000, start + (i + 1) * 50000000)
                                                  for i in range(int(count)))
    assert sum(map(len, intervals.values())) == 12201
    for row in rows:
        start, stop = map(from_iso, (row['start_utc'], row['end_exclusive_utc']))
        # The original file has no duplicate samples. Each sample's period contributes
        # its overlap with this window, including the frame that crosses midnight.
        duration = sum(max(0, min(b, stop) - max(a, start)) for a, b in intervals[row['source']])
        assert duration == int(row['covered_ns'])
        assert stop - start - duration == int(row['uncovered_ns'])
        print(row['source'], row['utc_date'], f'covered_ns={duration}', 'sample_oracle=equal')


def main(dest):
    dest.mkdir(parents=True, exist_ok=True)
    paths = {}
    for mode, name in [('json', 'handoff.json'), ('daily-csv', 'daily.csv'), ('gap-csv', 'gaps.csv')]:
        path = dest/name
        with path.open('w') as stream:
            subprocess.run([sys.executable, '-B', 'seamseed.py', '--window', START, END,
                            '--format', mode, 'data/ge-wlf.ms3'], cwd=ROOT, stdout=stream, check=True)
        paths[mode] = path
    with paths['daily-csv'].open(newline='') as f:
        daily = list(csv.DictReader(f))
    with paths['gap-csv'].open(newline='') as f:
        gaps = list(csv.DictReader(f))
    report = json.loads(paths['json'].read_text())
    assert len(daily) == len(report['window']['days']) == 6
    assert len(gaps) == 9
    check_sample_oracle(daily)
    count = 0
    for day, row in zip(report['window']['days'], daily):
        assert day['coverage_fraction'] == row['coverage_fraction']
        for gap in day['uncovered_intervals']:
            for side in ('left_record', 'right_record'):
                ref = gap[side]
                if ref is None:
                    continue
                r = report['records'][ref['record_index']]
                assert (r['file'], r['offset']) == (ref['file'], ref['offset'])
                with (ROOT/ref['file']).open('rb') as f:
                    f.seek(ref['offset'])
                    header = f.read(40)
                    assert header[:3] == b'MS\x03'
                    assert f.read(header[33]).decode('ascii') == day['source']
                    assert f'{struct.unpack_from("<I", header, 28)[0]:08x}' == r['crc_stored']
                count += 1
    assert count == 12
    print(f'CSV and JSON reopened: {len(daily)} source-days, {len(gaps)} uncovered intervals, {count} byte witnesses verified.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python3 demo/day_handoff.py OUTPUT_DIRECTORY')
    main(Path(sys.argv[1]))
