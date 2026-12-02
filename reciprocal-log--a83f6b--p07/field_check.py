"""Independently verify confirmed CSV rows against original CQ WW lines; export counts only."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
from pathlib import Path
import subprocess
import sys


def raw_log(path):
    rows = {}
    for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        tag, _, data = line.partition(':')
        if tag not in ('QSO', 'X-QSO'):
            continue
        freq, mode, day, hm, owner, rst, zone, peer, heard, copied, *_ = data.split()
        time = datetime.strptime(day + hm, '%Y-%m-%d%H%M')
        # Independent frequency-to-band mapping by ITU amateur HF band prefix.
        band = {1: '160m', 3: '80m', 7: '40m', 14: '20m', 21: '15m',
                28: '10m', 29: '10m'}[int(freq) // 1000]
        rows[f'{path.name}:{number}'] = (owner, peer, time, mode, band, (rst, int(zone)), (heard, int(copied)))
    return rows


def run(paths):
    raw = {}
    for path in sorted(paths):
        raw.update(raw_log(path))
        print(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}')
    command = [sys.executable, '-B', str(Path(__file__).with_name('reciprocal.py')), '--format', 'csv']
    csv_bytes = subprocess.check_output([*command, *map(str, paths)])
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode('utf-8'))))
    by_ref = {row['source']: row for row in rows}
    assert len(rows) == len(raw) == len(by_ref) and raw.keys() == by_ref.keys()
    counts = Counter(row['status'] for row in rows)
    verified = set()
    for ref, row in by_ref.items():
        if row['status'] != 'confirmed':
            continue
        peer_ref = row['peer_sources']
        reverse = by_ref[peer_ref]
        own, other = raw[ref], raw[peer_ref]
        assert reverse['peer_sources'] == ref and reverse['status'] == 'confirmed'
        assert own[:2] == (row['station'], row['worked']) == (other[1], other[0])
        assert own[3:5] == other[3:5] == (row['mode'], row['band'])
        assert own[5:7] == (other[6], other[5])
        assert row['sent'] == '/'.join(map(str, own[5])) and row['copied'] == '/'.join(map(str, own[6]))
        delta = (own[2] - other[2]).total_seconds() / 60
        assert delta == int(row['station_minus_peer_min']) == -int(reverse['station_minus_peer_min'])
        assert abs(delta) <= 3
        verified.add(tuple(sorted((ref, peer_ref))))
    print(f'{len(rows)} source rows; status counts {dict(sorted(counts.items()))}')
    print(f'{counts["confirmed"]} confirmed source rows in {len(verified)} reciprocal contacts verified.')
    for view in ('submitted', 'issues'):
        filtered = subprocess.check_output([*command, '--view', view, *map(str, paths)])
        actual = list(csv.DictReader(io.StringIO(filtered.decode('utf-8'))))
        expected = [row for row in rows if row['status'] != 'no-submission'
                    and (view != 'issues' or row['status'] != 'confirmed')]
        assert actual == expected
        print(f'{view} view: {len(actual)} rows; all fields identical to full CSV.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+', type=Path)
    run(parser.parse_args().logs)
