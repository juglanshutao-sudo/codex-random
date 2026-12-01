"""Replay the 40 independent reviewer schedules through the public CLI."""
from collections import Counter
import csv
from datetime import datetime, timedelta
import io
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

from spike import brute


def write(path, minutes, station, peer, exclude):
    lines = ['START-OF-LOG: 3.0', 'CONTEST: CQ-WW-SSB', f'CALLSIGN: {station}']
    for i, t in enumerate(minutes):
        time = datetime(2024, 10, 26, 23, 58) + timedelta(minutes=t)
        tag = 'X-QSO' if i == exclude else 'QSO'
        lines.append(f'{tag}: 14195 PH {time:%Y-%m-%d %H%M} {station} 59 14 {peer} 59 14')
    path.write_text('\n'.join([*lines, 'END-OF-LOG:']) + '\n', encoding='utf-8-sig')


def run(directory):
    a, b = (directory / name for name in ('Club Alpha.log', 'Club Bravo.log'))
    rng = random.Random(619310)
    counts = Counter()
    for case in range(40):
        x = rng.choices(range(9), k=rng.randint(3, 5))
        y = rng.choices(range(9), k=rng.randint(3, 5))
        window = case % 5
        write(a, x, 'DL1AAA/P', 'F2XYZ', 1)
        write(b, y, 'F2XYZ', 'DL1AAA/P', None)
        output = subprocess.check_output([sys.executable, '-B', str(Path(__file__).with_name('reciprocal.py')),
                                          '--format', 'csv', '--minutes', str(window), str(b), str(a)])
        rows = {r['source']: r for r in csv.DictReader(io.StringIO(output.decode()))}
        _, partners, free_left, free_right = brute(x, y, window)
        assert len(rows) == len(x) + len(y)
        for side, (home, remote, local, other, free) in enumerate(
                [(a, b, x, y, free_left), (b, a, y, x, free_right)]):
            for i, t in enumerate(local):
                row = rows[f'{home.name}:{i + 4}']
                peers = {edge[1 - side] for edge in partners if edge[side] == i}
                if peers:
                    status = 'ambiguous' if len(peers) > 1 or i in free else 'confirmed'
                else:
                    peers = {j for j, u in enumerate(other) if abs(u - t) <= window}
                    status = 'unpaired-competing' if peers else 'no-reciprocal'
                ordered = sorted(peers, key=lambda j: (other[j], j))
                assert row['status'] == status
                assert row['peer_sources'] == ' '.join(f'{remote.name}:{j + 4}' for j in ordered)
                assert row['station_minus_peer_min'] == ' '.join(f'{t - other[j]:+d}' for j in ordered)
                assert row['excluded_by_submitter'] == str(side == 0 and i == 1)
                counts[status] += 1
    print('40 schedules from independent review seed 619310; verified', sum(counts.values()), 'rows.')
    print(dict(sorted(counts.items())))


if __name__ == '__main__':
    with TemporaryDirectory() as path:
        run(Path(path))
