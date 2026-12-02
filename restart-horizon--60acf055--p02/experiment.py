"""Replay the preregistered 660-cell grid to stdout, in stable order."""
from pathlib import Path

from restart import csv_output, grid


def rows():
    examples = Path(__file__).resolve().parent / 'examples'
    for name in ('bimodal', 'constant', 'geometric'):
        yield from grid(examples / (name + '.csv'), range(1, 21), range(11), 4, 2)


if __name__ == '__main__':
    csv_output(rows())
