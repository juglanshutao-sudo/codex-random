"""Continuous periodic covering radius and active-list retirement sensitivity."""
import argparse
from itertools import product
from pathlib import Path

import numpy as np
from scipy.spatial import Voronoi, cKDTree

from experiment import write_csv
from measures import MESH
from torus import sample


def covering_radius(points):
    """Maximum nearest-site distance on the flat unit torus, to Qhull precision."""
    samples = np.asarray(points, dtype=float)
    offsets = np.array(list(product((-1, 0, 1), repeat=2)))
    tiles = (samples[None, :, :] + offsets[:, None, :]).reshape(-1, 2)
    vertices = Voronoi(tiles).vertices
    # Any translated central-cell vertex is represented by the nine tiles.
    interior = vertices[np.all((vertices >= -1e-12) & (vertices <= 1 + 1e-12), axis=1)]
    if not len(interior):
        raise ArithmeticError("No periodic Voronoi vertices intersect the fundamental square")
    tree = cKDTree(samples, boxsize=1)
    distance, _ = tree.query(interior % 1)
    index = np.argmax(distance)
    return float(distance[index]), tuple((interior[index] % 1).tolist())


def measure(output):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in range(4100, 4132):
        uniform = sample('global', seed, .075, 8192, 16)
        for k in (4, 16, 30):
            local = sample('bridson', seed, .075, 8192, k)
            for cap in (128, 1024, 8192):
                cost = min(cap, local.attempts)
                for method, trace in (('bridson', local), ('global', uniform)):
                    points = trace.at(cost)
                    radius, (x, y) = covering_radius(points)
                    grid_radius = max(cKDTree(points, boxsize=1).query(MESH)[0])
                    if not grid_radius - 1e-11 <= radius <= grid_radius + np.sqrt(2)/128 + 1e-11:
                        raise ArithmeticError('Raster estimate violates nearest-site Lipschitz bound')
                    rows.append(dict(seed=seed, k=k, cap=cap, actual=cost, method=method,
                                     count=len(points), radius=radius, mesh_radius=grid_radius,
                                     witness_x=x, witness_y=y))
    write_csv(output / 'cover_trials.csv', rows)
    draws = np.random.default_rng(9270).integers(32, size=(10000,32))
    summary = []
    for k, cap in product((4,16,30),(128,1024,8192)):
        pair = [r for r in rows if (r['k'],r['cap']) == (k,cap)]
        for metric in ('count','radius','mesh_radius'):
            delta = np.array([a[metric]-b[metric] for a,b in zip(pair[::2],pair[1::2])])
            lo, hi = np.quantile(delta[draws].mean(axis=1), [.025,.975])
            summary.append(dict(k=k,cap=cap,metric=metric,delta=delta.mean(),lower=lo,upper=hi))
    write_csv(output / 'cover_summary.csv', summary)
    print(f'{len(rows)} point sets, {len(summary)} paired summary rows')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    measure(parser.parse_args().output)
