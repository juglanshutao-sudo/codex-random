"""Map phase persistence, count gap and hysteresis margin to migration cost."""
import argparse
import csv
from pathlib import Path

from model import replay, summarize
from tierturn import crossover, total


def paired_trace(duration, advantage, epochs=96):
    """Two balanced sets with a deterministic change every duration epochs."""
    for epoch in range(epochs):
        hot_group = (epoch // duration) % 2
        yield [p for p in range(8)
               for _ in range(20 + (advantage if p // 4 == hot_group else -advantage))]


def sweep():
    for duration in (1, 2, 4, 8, 16, 32):
        for advantage in (1, 2, 4):
            trace = list(paired_trace(duration, advantage))
            instant = summarize(replay(trace, 4, 'instant'))
            for margin in (0, 1, 2, 3, 4, 6, 8, 10):
                delayed = summarize(replay(trace, 4, 'hysteresis', margin))
                cross = crossover(delayed, instant)
                yield dict(phase_epochs=duration, count_gap=2*advantage, margin=margin,
                           extra_fast=delayed['fast'] - instant['fast'],
                           copies_saved=instant['copies'] - delayed['copies'],
                           price4_saving=total(instant, 4) - total(delayed, 4),
                           crossover=cross.get('price', ''), relation=cross['relation'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    rows = list(sweep())
    with parser.parse_args().output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
