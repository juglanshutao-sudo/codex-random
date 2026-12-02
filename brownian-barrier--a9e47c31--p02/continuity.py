"""Explore a shifted continuous approximation to a genuinely discrete upper barrier."""
import argparse
import math
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve

from experiment import write_csv


def discrete(h, grid, cells):
    """Propagate surviving density below h over grid dates with midpoint quadrature."""
    dt = 1 / grid
    dx = (h + 10.) / cells
    centers = -10. + (np.arange(cells) + .5)*dx

    def density(displacement):
        return np.exp(-displacement**2/(2*dt))/math.sqrt(2*math.pi*dt)

    alive = density(centers)
    kernel = density(dx*np.arange(1-cells, cells))
    for _ in range(1, grid):
        alive = dx * fftconvolve(alive, kernel, mode='same')
    return 1 - dx * alive.sum()


def run(output):
    rows = []
    for h in [.05, .5, 1., 2.]:
        for m in [1, 4, 16, 64]:
            coarse = discrete(h, m, 1024)
            medium = discrete(h, m, 2048)
            fine = discrete(h, m, 4096)
            unshifted = math.erfc(h/math.sqrt(2))
            shifted = math.erfc((h + .5826/math.sqrt(m))/math.sqrt(2))
            rows.append(dict(barrier=h, intervals=m, oracle_1024=coarse, oracle_2048=medium,
                             oracle_4096=fine, final_mesh_change=abs(medium-fine),
                             continuous=unshifted, shifted_approx=shifted,
                             unshifted_minus_discrete=unshifted-fine,
                             shifted_minus_discrete=shifted-fine))
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/'continuity.csv', rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
