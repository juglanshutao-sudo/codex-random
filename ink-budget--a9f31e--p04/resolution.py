"""Measure whether the portrait result survives resizing or a change of window scale."""
import argparse
import csv
from pathlib import Path

import numpy as np

from experiment import PHOTO
from halftone import METHODS, binarize, box_mean, load_target


def measurements():
    for width in (64, 96, 128, 192, 256, 320, 384):
        target = load_target(PHOTO, width=width)
        for method in METHODS:
            error = binarize(target, method) - target
            for scale, window in [('pixel', 8), ('relative', max(1, round(width / 24)))]:
                local = box_mean(error, window)
                yield dict(width=width, height=target.shape[0], method=method, scale=scale,
                           window=window, windows=local.size,
                           rmse=format(float(np.sqrt(np.mean(local**2))), '.12g'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = list(measurements())
    with args.output.open('x', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
