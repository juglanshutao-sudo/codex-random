"""Audit balance, sample identity and listener-file contents in a generated session."""
import argparse
import csv
import hashlib
import itertools
import json
import subprocess
import wave
from collections import Counter, defaultdict
from pathlib import Path

from listening import GAPS, MARGIN, RATE, ROOT, TRACKS


def read_table(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def check(folder):
    key = read_table(folder / 'conductor.csv')
    cells, pairs = defaultdict(Counter), defaultdict(Counter)
    sources = {k: subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(ROOT / path),
                                          '-f', 's16le', '-']) for k, path in TRACKS.items()}
    groups = json.loads((folder / 'design.json').read_text())['gaps']
    assert len(key) == len(groups) * 16
    for person in range(1, 5):
        public = folder / f'listener-{person}'
        responses = read_table(public / 'card.csv')
        rows = [row for row in key if int(row['listener']) == person]
        assert len(rows) == len(responses) == len(groups) * 4
        assert {p.name for p in public.iterdir()} == {'card.csv', *(f'{i:02}.wav' for i in range(1, len(groups)+1))}
        for block, gap in enumerate(groups, 1):
            lo, hi = GAPS[gap]
            entries = [r for r in rows if int(r['block']) == block]
            assert [int(r['play']) for r in entries] == [1, 2, 3, 4]
            with wave.open(str(public / f'{block:02}.wav'), 'rb') as w:
                assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
                pcm = w.readframes(w.getnframes())
            names = []
            for r in entries:
                slot, k = int(r['play']), r['condition']
                names.append(k)
                assert r['gap'] == gap
                start = round(float(r['start_s']) * RATE)
                audio_slice = pcm[2*(start + MARGIN):2*(start + MARGIN + hi-lo)]
                assert audio_slice == sources[k][2*lo:2*hi]
                card = responses[(block-1)*4+slot-1]
                assert card['start_s'] == r['start_s'] and not card['heard'] and not card['detail']
                cells[gap][slot, k] += 1
            pairs[gap].update(zip(names, names[1:]))
    for gap in groups:
        assert cells[gap] == Counter(itertools.product(range(1, 5), TRACKS))
        assert pairs[gap] == Counter(itertools.permutations(TRACKS, 2))
    return {'gaps': groups, 'listener_packets': 4, 'verified_gap_slices': len(key),
            'distinct_position_conditions_per_gap': 16, 'distinct_ordered_neighbors_per_gap': 12,
            'conductor_sha256': hashlib.sha256((folder / 'conductor.csv').read_bytes()).hexdigest(),
            'real_responses_collected_by_this_check': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    print(json.dumps(check(p.parse_args().folder), indent=2))
