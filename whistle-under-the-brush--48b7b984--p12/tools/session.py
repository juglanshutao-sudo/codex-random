"""Make a private conductor key and four counterbalanced listener packets."""
import argparse
import csv
import json
import random
import tempfile
from pathlib import Path

from listening import GAPS, MARGIN, RATE, TRACKS, excerpt, joined, write_wav


def write_table(path, header, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def prepare(target, seed, gaps):
    if target.exists():
        raise ValueError(f'Output exists: {target}')
    if len(set(gaps)) != len(gaps):
        raise ValueError('Choose distinct gaps')
    rng = random.Random(seed)
    sounds = {gap: {k: excerpt(k, gap) for k in TRACKS} for gap in gaps}
    orders = {}
    for gap in gaps:
        perm = list(TRACKS)
        rng.shuffle(perm)
        # Williams design: every ordered pair occurs once in the four rows.
        orders[gap] = [[perm[(x + shift) % 4] for x in (0, 1, 3, 2)] for shift in range(4)]
        rng.shuffle(orders[gap])
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / 'session'
        stage.mkdir()
        key = []
        for person in range(4):
            folder = stage / f'listener-{person + 1}'
            folder.mkdir()
            card = []
            for block, gap in enumerate(gaps, 1):
                order = orders[gap][person]
                write_wav(folder / f'{block:02}.wav', joined([sounds[gap][k] for k in order]))
                lo, hi = GAPS[gap]
                seconds = (hi - lo + 2 * MARGIN) / RATE
                for pos, condition in enumerate(order):
                    onset = round(pos * (seconds + .78), 3)
                    card.append([block, pos + 1, onset, '', '', ''])
                    key.append([person + 1, block, pos + 1, gap, condition, onset])
            write_table(folder / 'card.csv', ['block', 'play', 'start_s', 'heard', 'detail', 'replays'], card)
        write_table(stage / 'conductor.csv', ['listener', 'block', 'play', 'gap', 'condition', 'start_s'], key)
        (stage / 'design.json').write_text(json.dumps({'seed': seed, 'gaps': gaps}) + '\n')
        stage.rename(target)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('new_folder', type=Path)
    p.add_argument('--seed', type=int, required=True)
    p.add_argument('--gaps', nargs='+', choices=GAPS, default=['G2', 'G4', 'G7'])
    args = p.parse_args()
    try:
        prepare(args.new_folder, args.seed, args.gaps)
    except ValueError as exc:
        p.error(str(exc))
