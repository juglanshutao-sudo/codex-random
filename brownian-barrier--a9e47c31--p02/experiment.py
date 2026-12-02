"""Compare endpoint monitoring and conditional bridge weights on shared Brownian paths."""
import argparse
import csv
import json
import math
import platform
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy
from scipy.special import erfcx


def scaled(value, sigma, time_scale):
    """Compute value / sigma / time_scale without under/overflow in intermediates."""
    v, ev = math.frexp(value)
    vol, es = math.frexp(sigma)
    time, et = math.frexp(time_scale)
    try:
        result = math.ldexp(v / vol / time, ev - es - et)
    except OverflowError as exc:
        raise ValueError('standardized parameter exceeds binary64 range') from exc
    if (result == 0. and value != 0.) or abs(result) > 1e150:
        raise ValueError('standardized parameter outside supported numerical range')
    return result


def continuous(h, mu, sigma, horizon):
    """First-passage probability for X(t) = mu*t + sigma*W(t), X(0)=0."""
    if h <= 0:
        return 1.
    a = scaled(h, sigma, math.sqrt(horizon))
    b = scaled(mu, sigma, 1/math.sqrt(horizon))
    upper = (a - b) / math.sqrt(2)
    lower = (a + b) / math.sqrt(2)
    # Rescale the Gaussian tail before multiplying, even for large positive drift.
    if lower >= 0:
        reflected = 0.5 * erfcx(lower) * math.exp(-upper * upper)
    else:
        reflected = 0.5 * math.erfc(lower) * math.exp(2*a*b)
    return min(1., 0.5 * math.erfc(upper) + reflected)


def scores(points, h, variance):
    """Return observed hits and conditional continuous hits for each equal-step path."""
    hit = (points >= h).any(axis=1)
    weight = np.ones(len(points))
    gaps = h - points[~hit]
    exponent = 2 * gaps[:, :-1] * gaps[:, 1:] / variance
    # Log survival per interval. Use expm1 near a touch and log1p in the tail.
    near = exponent <= math.log(2)
    log_survival = np.empty_like(exponent)
    with np.errstate(divide='ignore'):
        log_survival[near] = np.log(-np.expm1(-exponent[near]))
    log_survival[~near] = np.log1p(-np.exp(-exponent[~near]))
    weight[~hit] = -np.expm1(log_survival.sum(axis=1))
    return hit, weight


def moments(values):
    return float(values.sum()), float(np.square(values).sum())


def mean_se(total, square, n):
    if not math.isfinite(total) or not math.isfinite(square):
        raise ValueError('nonfinite sample moments')
    mean = total/n
    # Clamp a possible tiny negative from roundoff for a constant sample.
    variance = max(0., (square - total*mean)/(n-1))
    return mean, math.sqrt(variance/n)


def replicate(seed, paths, grids, barriers, mu, sigma, horizon):
    finest = max(grids)
    drift = scaled(mu, sigma, 1/math.sqrt(horizon))
    rng = np.random.Generator(np.random.PCG64(seed))
    increments = rng.standard_normal((paths, finest))*math.sqrt(1/finest) + drift/finest
    endpoints = np.column_stack((np.zeros(paths), increments.cumsum(axis=1)))
    records = []
    for h in barriers:
        level = scaled(h, sigma, math.sqrt(horizon))
        for grid in grids:
            points = endpoints[:, ::finest//grid]
            discrete, bridge = scores(points, level, 1/grid)
            bsum, bsq = moments(bridge)
            dsum, dsq = moments(bridge - discrete)
            records.append(dict(seed=seed, barrier=h, intervals=grid, n=paths,
                                discrete_count=int(discrete.sum()), bridge_sum=bsum,
                                bridge_square_sum=bsq, gap_sum=dsum, gap_square_sum=dsq))
    return records


def summarize(records, mu, sigma, horizon):
    groups = defaultdict(list)
    for row in records:
        groups[row['barrier'], row['intervals']].append(row)
    summary = []
    for (h, grid), group in groups.items():
        def total(field):
            return sum(row[field] for row in group)
        n = total('n')
        exact = continuous(h, mu, sigma, horizon)
        hits = total('discrete_count')
        d, d_se = mean_se(hits, hits, n)
        b, b_se = mean_se(total('bridge_sum'), total('bridge_square_sum'), n)
        gap, gap_se = mean_se(total('gap_sum'), total('gap_square_sum'), n)
        z = (b - exact) / b_se if b_se else None
        level = scaled(h, sigma, math.sqrt(horizon))
        drift = scaled(mu, sigma, 1/math.sqrt(horizon))
        terminal = 0.5*math.erfc((level-drift)/math.sqrt(2))
        summary.append(dict(barrier=h, intervals=grid, n=n, continuous_exact=exact,
                            discrete_exact=terminal if grid == 1 else None,
                            discrete=d, discrete_se=d_se, bridge=b, bridge_se=b_se,
                            gap=gap, paired_gap_se=gap_se, bridge_z=z,
                            bridge_within_4se=abs(b-exact) <= 4*b_se,
                            gap_lower_4se=gap-4*gap_se,
                            zero_discrete_hits_upper95=-math.expm1(math.log(.05)/n) if not hits else None))
    return summary


def write_csv(path, records):
    with path.open('w', newline='', encoding='utf8') as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--paths', type=int, default=8192, help='independent paths per seed')
    parser.add_argument('--seeds', nargs='+', type=int, default=list(range(2026120101, 2026120109)))
    parser.add_argument('--grids', nargs='+', type=int, default=[1, 4, 16, 64])
    parser.add_argument('--barriers', nargs='+', type=float, default=[0.5, 1., 2.])
    parser.add_argument('--drift', type=float, default=0., help='drift per unit time')
    parser.add_argument('--sigma', type=float, default=1., help='volatility per square-root unit time')
    parser.add_argument('--horizon', type=float, default=1.)
    args = parser.parse_args()
    if args.paths < 2 or any(seed < 0 for seed in args.seeds):
        parser.error('paths per seed must be at least two and seeds nonnegative')
    if any(g <= 0 or max(args.grids) % g for g in args.grids):
        parser.error('every grid must be positive and divide the largest grid')
    if any(len(x) != len(set(x)) for x in (args.seeds, args.grids, args.barriers)):
        parser.error('seeds, grids and barriers must each be unique')
    if not math.isfinite(args.drift) or any(not math.isfinite(x) or x <= 0
                                            for x in [args.horizon, args.sigma, *args.barriers]):
        parser.error('drift must be finite; horizon, sigma and barriers finite and positive')
    try:
        results = []
        for seed in args.seeds:
            results.extend(replicate(seed, args.paths, args.grids, args.barriers, args.drift,
                                     args.sigma, args.horizon))
        rows = summarize(results, args.drift, args.sigma, args.horizon)
    except ValueError as err:
        parser.error(str(err))
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output/'replicates.csv', results)
    write_csv(args.output/'summary.csv', rows)
    metadata = {k: v for k,v in vars(args).items() if k != 'output'}
    metadata.update(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                    generator='PCG64', normal='numpy.Generator.standard_normal')
    (args.output/'environment.json').write_text(json.dumps(metadata, indent=2)+'\n')
    print('    h  grid    grid hit     bridge      exact   gap (paired SE)   bridge z')
    for row in rows:
        z = row['bridge_z']
        print(f"{row['barrier']:5.2f} {row['intervals']:5d}  {row['discrete']:10.7g} "
              f"{row['bridge']:10.7g} {row['continuous_exact']:10.7g} "
              f"{row['gap']:9.6g} ({row['paired_gap_se']:.4g}) "
              f"{z if z is not None else float('nan'):10.3g}")


if __name__ == '__main__':
    main()
