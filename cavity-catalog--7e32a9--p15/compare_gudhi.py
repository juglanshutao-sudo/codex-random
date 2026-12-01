"""Compare persistence interval multisets and threshold counts with independent oracles."""
import json
from collections import Counter
from math import isinf
from random import Random

import gudhi
import numpy as np

from catalog import catalog, section

SEED = 150412
SAMPLES = 256


def compare(image):
    ours = catalog(image)
    reference = gudhi.CubicalComplex(top_dimensional_cells=np.array(image))
    reference.persistence(homology_coeff_field=2)
    for dimension, bars in enumerate(ours):
        actual = Counter((b["birth"], b["death"]) for b in bars)
        expected = Counter((int(a), None if isinf(b) else int(b))
                           for a, b in reference.persistence_intervals_in_dimension(dimension))
        if actual != expected:
            raise AssertionError(f"dimension {dimension}, input {image}: {actual} != {expected}")
    checks = 0
    values = sorted({value for row in image for value in row})
    for threshold in [values[0] - 1, *values]:
        readout = section(image, threshold, bars=ours)
        for dimension, field in enumerate(("components", "holes")):
            live = [number for number, bar in enumerate(ours[dimension])
                    if bar["birth"] <= threshold and (bar["death"] is None or threshold < bar["death"])]
            if sorted(region["bar"] for region in readout[field]) != live:
                raise AssertionError(f"threshold {threshold}, {field}, input {image}")
            checks += 1
    return [len(bars) for bars in ours], checks


def main():
    rng = Random(SEED)
    sizes = [(1, 1), (1, 8), (8, 1), (3, 5), (5, 3), (8, 8), (11, 13), (13, 11)]
    rows = []
    for number in range(SAMPLES):
        width, height = sizes[number % len(sizes)]
        levels = (2, 4, 16, 256)[number // len(sizes) % 4]
        image = [[rng.randrange(levels) for _ in range(width)] for _ in range(height)]
        bars, checks = compare(image)
        rows.append(dict(id=number, width=width, height=height, levels=levels,
                         H0_bars=bars[0], H1_bars=bars[1], threshold_checks=checks))
    print(json.dumps(dict(seed=SEED, samples=SAMPLES, gudhi=gudhi.__version__,
                          numpy=np.__version__, checked_bar_totals=[
                              sum(r["H0_bars"] for r in rows), sum(r["H1_bars"] for r in rows)],
                          threshold_checks=sum(r["threshold_checks"] for r in rows),
                          rows=rows), indent=2))


if __name__ == "__main__":
    main()
