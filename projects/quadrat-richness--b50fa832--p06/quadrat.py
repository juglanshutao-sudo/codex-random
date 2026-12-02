"""Finite-landscape incidence generation, survey design and richness estimation."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np


PATTERNS = ("independent", "patch1", "patch3", "patch5", "bands")
BOUNDARIES = ("torus", "fixed")
DESIGNS = ("nearest", "uniform", "stratified")


def rng_for(*key):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(key)))


def occupancy_counts(margin):
    if margin == "homogeneous":
        return np.full(48, 64, dtype=int)
    if margin != "heavy":
        raise ValueError("unknown occupancy margin")
    weights = np.geomspace(1, 128, 48)
    shares = weights * (3072 / weights.sum())
    counts = shares.astype(int)
    counts[np.argsort(counts - shares, kind="stable")[:3072 - counts.sum()]] += 1
    return counts


def make_map(side, counts, pattern, boundary, rng):
    """Return (side**2, species) boolean array. Index y*side+x labels a cell."""
    counts = np.asarray(counts)
    if side < 1 or counts.ndim != 1 or not len(counts) or counts.dtype.kind not in "iu":
        raise ValueError("use positive side and a nonempty vector of integer occupancies")
    if counts.min() < 0 or counts.max() > side**2:
        raise ValueError("occupancies must be between zero and the number of cells")
    if pattern not in PATTERNS or boundary not in BOUNDARIES:
        raise ValueError("unknown placement pattern or boundary")
    cells = side**2
    field = np.zeros((cells, len(counts)), dtype=bool)
    rows = np.arange(cells) // side
    if pattern.startswith("patch"):
        radius = int(pattern[-1])
        axis = np.arange(-radius, radius + 1)
        dx, dy = np.meshgrid(axis, axis)
        disk = dx**2 + dy**2 <= radius**2
        dx, dy = dx[disk], dy[disk]

    for i, n in enumerate(counts):
        if pattern == "independent":
            chosen = rng.choice(cells, n, replace=False)
        elif pattern == "bands":
            preferred = (rows - rng.integers(4)) % 4 < 2
            first = rng.permutation(np.flatnonzero(preferred))
            second = rng.permutation(np.flatnonzero(~preferred))
            chosen = np.concatenate((first, second))[:n]
        else:
            remaining = int(n)
            if remaining == cells:
                field[:, i] = True
                continue
            while remaining:
                cx, cy = rng.integers(side, size=2)
                x, y = cx + dx, cy + dy
                if boundary == "torus":
                    sites = (y % side) * side + x % side
                else:
                    inside = (x >= 0) & (x < side) & (y >= 0) & (y < side)
                    sites = y[inside] * side + x[inside]
                sites = np.unique(sites)
                fresh = sites[~field[sites, i]]
                if len(fresh) > remaining:
                    fresh = rng.choice(fresh, remaining, replace=False)
                field[fresh, i] = True
                remaining -= len(fresh)
            continue
        field[chosen, i] = True
    return field


def distance_squared(x1, y1, x2, y2, side, boundary):
    dx, dy = np.abs(x1 - x2), np.abs(y1 - y2)
    if boundary == "torus":
        dx, dy = np.minimum(dx, side - dx), np.minimum(dy, side - dy)
    return dx**2 + dy**2


def choose_plots(side, plots, design, boundary, rng):
    cells = side**2
    if not 2 <= plots <= cells:
        raise ValueError("plots must be between 2 and the number of cells")
    if boundary not in BOUNDARIES or design not in DESIGNS:
        raise ValueError("unknown design or boundary")
    if design == "uniform":
        return rng.choice(cells, plots, replace=False)
    if design == "stratified":
        width = math.isqrt(plots)
        if width**2 != plots or side % width:
            raise ValueError("stratified plots must form equal square strata dividing the side")
        span = side // width
        sy, sx = np.divmod(np.arange(plots), width)
        oy, ox = rng.integers(span, size=(2, plots))
        return (sy * span + oy) * side + sx * span + ox

    focal = int(rng.integers(cells))
    sites = rng.permutation(cells)
    dist = distance_squared(sites % side, sites // side, focal % side, focal // side, side, boundary)
    return sites[np.argsort(dist, kind="stable")[:plots]]


def estimate(freq, plots):
    observed = int(np.count_nonzero(freq))
    q1 = int(np.count_nonzero(freq == 1))
    q2 = int(np.count_nonzero(freq == 2))
    adjustment = (plots - 1) / plots
    unseen = q1**2 / (2 * q2) if q2 else q1 * (q1 - 1) / 2
    return dict(observed=observed, q1=q1, q2=q2,
                jack1=observed + adjustment * q1, chao2=observed + adjustment * unseen)


def effort(sites, side, boundary):
    """Diameter and open greedy route from smallest index, in grid-cell units."""
    sites = np.sort(sites)
    x, y = sites % side, sites // side
    d = np.sqrt(distance_squared(x[:, None], y[:, None], x, y, side, boundary))
    spread = float(d.max())
    current, route = 0, 0.
    for _ in range(len(sites) - 1):
        d[:, current] = np.inf
        nxt = int(np.argmin(d[current]))
        route += float(d[current, nxt])
        current = nxt
    return spread, route


def survey(field, side, sites, boundary, totals=None):
    if totals is None:
        totals = field.sum(axis=0)
    freq = field[sites].sum(axis=0)
    result = estimate(freq, len(sites))
    truth = int(np.count_nonzero(totals))
    mass = int(totals.sum())
    diameter, route = effort(sites, side, boundary)
    result.update(truth=truth,
                  species_fraction=result["observed"] / truth if truth else None,
                  incidence_coverage=float(totals[freq > 0].sum() / mass) if mass else None,
                  diameter=diameter, route=route)
    return result


def read_map(path):
    """Strict complete grid with x,y then one 0/1 column per named species."""
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        if (len(header) < 3 or header[:2] != ["x", "y"] or
                len(set(header)) != len(header) or any(not h.strip() for h in header)):
            raise ValueError("header needs x,y and unique nonempty species names")
        coords = {}
        for line, row in enumerate(reader, start=2):
            if len(row) != len(header) or any(v not in ("0", "1") for v in row[2:]):
                raise ValueError(f"line {line}: require one 0/1 per species")
            x, y = int(row[0]), int(row[1])
            if min(x, y) < 0 or (x, y) in coords:
                raise ValueError(f"line {line}: negative or duplicate coordinates")
            coords[x, y] = [v == "1" for v in row[2:]]
    side = math.isqrt(len(coords))
    if not side or len(coords) != side**2 or any(max(c) >= side for c in coords):
        raise ValueError("require every cell of a complete zero-based square grid")
    return np.array([coords[i % side, i // side] for i in range(side**2)]), side, header[2:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--map", type=Path, help="complete square-grid incidence CSV")
    source.add_argument("--counts", help="comma-separated occupied cell counts")
    parser.add_argument("--side", type=int, default=32, help="generated square side (default 32)")
    parser.add_argument("--pattern", choices=PATTERNS, default="patch3", help="generated map pattern")
    parser.add_argument("--boundary", choices=BOUNDARIES, default="torus")
    parser.add_argument("--design", choices=DESIGNS, default="stratified")
    parser.add_argument("--plots", type=int, default=16)
    parser.add_argument("--seed", type=int, default=618273)
    args = parser.parse_args()
    try:
        if args.map:
            field, side, names = read_map(args.map)
        else:
            counts = [int(v) for v in args.counts.split(",")]
            side = args.side
            field = make_map(side, counts, args.pattern, args.boundary, rng_for(args.seed, 0))
            names = [f"sp{i + 1}" for i in range(len(counts))]
        sites = choose_plots(side, args.plots, args.design, args.boundary, rng_for(args.seed, 1))
        result = survey(field, side, sites, args.boundary)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    result.update(seed=args.seed, side=side, design=args.design, boundary=args.boundary,
                  cells=[[int(s % side), int(s // side)] for s in sites],
                  occupied_cells=dict(zip(names, field.sum(axis=0).tolist())),
                  sample_frequencies=dict(zip(names, field[sites].sum(axis=0).tolist())))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
