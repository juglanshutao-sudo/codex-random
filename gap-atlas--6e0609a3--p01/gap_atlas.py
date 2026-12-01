"""Paired, irregular time-series interpolation experiments and CSV reconstruction."""
import argparse
import csv
import json
import math
import os
import platform
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import scipy
from scipy.interpolate import PchipInterpolator

FAMILIES = ('oscillation', 'transition', 'kink', 'pulse')
NOISE_LEVELS = (0.0, 0.025)
PREDICTION_COLUMNS = ('linear', 'pchip', 'status')


@dataclass(frozen=True)
class Config:
    seed: int = 20261201
    trials: int = 128
    points: int = 121
    loss: float = 0.25
    burst_size: int = 6
    bootstrap: int = 2000

    def validate(self):
        if self.seed < 0 or self.trials < 2 or self.points < 5:
            raise ValueError('require nonnegative seed, at least 2 trials and at least 5 points')
        if not 0 < self.loss < 1 or self.burst_size < 1 or self.bootstrap < 2:
            raise ValueError('require 0 < loss < 1, positive burst size and at least 2 bootstrap draws')


def fit(t, y, query):
    """Return linear and PCHIP predictions. Outside the observed hull both are NaN."""
    return (np.interp(query, t, y, left=np.nan, right=np.nan),
            PchipInterpolator(t, y, extrapolate=False)(query))


def composition(total, parts, rng):
    """Uniform weak composition by stars and bars."""
    cuts = np.sort(rng.choice(total + parts - 1, parts - 1, replace=False))
    return np.diff(np.r_[-1, cuts, total + parts - 1]) - 1


def paired_masks(points, loss, burst_size, rng):
    """Condition independent interior losses on at least one omission, match the burst count."""
    n = points - 2
    iid = np.zeros(points, dtype=bool)
    # Invert the CDF for the first success conditional on occurring within n trials.
    log_survival = np.log1p(-loss)
    prob_nonempty = -np.expm1(n * log_survival)
    first = min(n - 1, int(np.log1p(-rng.random() * prob_nonempty) / log_survival))
    iid[first + 1] = True
    iid[first + 2:-1] = rng.random(n - first - 1) < loss
    count = int(iid.sum())
    runs = min(math.ceil(count / burst_size), n - count + 1)
    lengths = composition(count - runs, runs, rng) + 1
    gaps = composition(n - count - (runs - 1), runs + 1, rng)
    burst = np.zeros(points, dtype=bool)
    start = 1 + gaps[0]
    for i, length in enumerate(lengths):
        burst[start:start + length] = True
        start += length + 1 + gaps[i + 1]
    return iid, burst


def gap_geometry(t, missing):
    held = np.flatnonzero(missing)
    obs = np.flatnonzero(~missing)
    right = np.searchsorted(obs, held)
    spans = t[obs[right]] - t[obs[right - 1]]
    runs = np.split(held, np.flatnonzero(np.diff(held) != 1) + 1)
    return len(runs), max(map(len, runs)), spans


def signal(t, family, rng):
    if family == 'oscillation':
        phase, harmonic = rng.uniform(0, 2 * np.pi, 2)
        return np.sin(2*np.pi*1.4*t + phase) + 0.28*np.sin(2*np.pi*3.2*t + harmonic)
    center = rng.uniform(.25, .75)
    if family == 'transition':
        width = rng.uniform(.035, .09)
        return .2*t + 1/(1 + np.exp(-(t-center)/width))
    if family == 'kink':
        return .6*t - 1.8*np.maximum(t-center, 0.)
    width = rng.uniform(.012, .032)
    return .15*t + np.exp(-.5*((t-center)/width)**2)


def simulate(cfg):
    cfg.validate()
    rows = []
    for trial in range(cfg.trials):
        # Named stream indices make trial i reproducible when the ensemble grows.
        def stream(index):
            return np.random.default_rng(np.random.SeedSequence([cfg.seed, trial, index]))
        increments = stream(0).lognormal(0, .38, cfg.points - 1)
        time = np.r_[0., np.cumsum(increments)]
        time /= time[-1]
        masks = paired_masks(cfg.points, cfg.loss, cfg.burst_size, stream(1))
        geometries = [gap_geometry(time, mask) for mask in masks]
        for index, family in enumerate(FAMILIES):
            rng = stream(2 + index)
            truth = signal(time, family, rng)
            noise = rng.standard_normal(cfg.points) * np.ptp(truth)
            for level in NOISE_LEVELS:
                observation = truth + level * noise
                for pattern, mask, geo in zip(('iid', 'burst'), masks, geometries):
                    runs, longest, spans = geo
                    values = fit(time[~mask], observation[~mask], time[mask])
                    err_l, err_p = [np.asarray(x - truth[mask]) for x in values]
                    rmse_l, rmse_p = [float(np.sqrt(np.mean(e*e))) for e in (err_l, err_p)]
                    # Exact linear regions can have floating-point-only residuals.
                    tol = 128 * np.finfo(float).eps * max(1., float(np.max(np.abs(truth))))
                    gain = float(1 - rmse_p/rmse_l) if rmse_l > tol else None
                    rows.append(dict(trial=trial, family=family, noise=level, pattern=pattern,
                                     held_out=int(mask.sum()), runs=runs, longest_run=longest,
                                     median_bracket=float(np.median(spans)),
                                     max_bracket=float(np.max(spans)), linear_rmse=rmse_l,
                                     pchip_rmse=rmse_p, linear_mae=float(np.mean(abs(err_l))),
                                     pchip_mae=float(np.mean(abs(err_p))), gain=gain))
    return rows


def median_interval(values, rng, count):
    if len(values) == 0:
        return None, [None, None]
    # Bound temporary arrays when running larger user-configured trials.
    medians = []
    batch = max(1, 500_000 // len(values))
    for start in range(0, count, batch):
        draw = rng.choice(values, (min(batch, count - start), len(values)), replace=True)
        medians.extend(np.median(draw, axis=1))
    return float(np.median(values)), np.quantile(medians, [.025, .975]).tolist()


def summarize(rows, cfg):
    groups = []
    for family in FAMILIES:
        for level in NOISE_LEVELS:
            for pattern in ('iid', 'burst'):
                group = [r for r in rows if (r['family'], r['noise'], r['pattern']) == (family,level,pattern)]
                gain = [r['gain'] for r in group if r['gain'] is not None]
                rng = np.random.default_rng([cfg.seed, 76012, len(groups)])
                center, ci = median_interval(gain, rng, cfg.bootstrap)
                groups.append(dict(family=family, noise=level, pattern=pattern, n=len(group),
                                   n_gain=len(gain), median_gain=center, gain_interval=ci,
                                   **{'median_' + k: float(np.median([r[k] for r in group]))
                                      for k in ('linear_rmse','pchip_rmse','longest_run','median_bracket')}))
    primary = groups[0]
    # Other configurations are sensitivity runs, with no preregistered pass/fail verdict.
    same_protocol = cfg == Config()
    supported = (primary['median_gain'] > .20 and primary['gain_interval'][0] > 0
                 if same_protocol and primary['n_gain'] == cfg.trials else None)
    return dict(config=asdict(cfg), versions=dict(python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__), primary=dict(
                    condition='oscillation/noise=0/iid', preregistered=same_protocol,
                    median_gain=primary['median_gain'], gain_interval=primary['gain_interval'],
                    supported=supported), groups=groups)


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fill_csv(src, dst):
    if src.resolve() == dst.resolve() or (dst.exists() and os.path.samefile(src, dst)):
        raise ValueError('input and output must be distinct files')
    with src.open(encoding='utf-8-sig', newline='') as fp:
        reader = csv.DictReader(fp)
        fields = reader.fieldnames or []
        if (len(set(fields)) != len(fields) or not {'time','value'} <= set(fields)
                or set(fields).intersection(PREDICTION_COLUMNS)):
            raise ValueError('require unique time,value columns and no linear,pchip,status columns')
        rows = list(reader)
    times, values = [], []
    for line, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f'row {line}: unexpected column count')
        try:
            time = float(row['time'])
            raw = row['value'].strip()
            value = float(raw) if raw else np.nan
        except ValueError as exc:
            raise ValueError(f'row {line}: invalid time or value') from exc
        if not np.isfinite(time) or (raw and not np.isfinite(value)):
            raise ValueError(f'row {line}: expected finite time and finite or blank value')
        times.append(time)
        values.append(value)
    t, y = np.array(times), np.array(values)
    if np.any(t[1:] <= t[:-1]):
        raise ValueError('timestamps must be strictly increasing')
    observed = np.isfinite(y)
    if observed.sum() < 2:
        raise ValueError('need at least two finite observations')
    lin, cubic = fit(t[observed], y[observed], t)
    for idx, row in enumerate(rows):
        if observed[idx]:
            row.update(linear=row['value'], pchip=row['value'], status='observed')
        elif np.isfinite(lin[idx]):
            row.update(linear=repr(float(lin[idx])), pchip=repr(float(cubic[idx])), status='filled')
        else:
            row.update(linear='', pchip='', status='unbracketed')
    # Parse and calculate before replacing the destination to preserve it on errors.
    with tempfile.NamedTemporaryFile(dir=dst.parent, delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        write_csv(temp_path, fields + list(PREDICTION_COLUMNS), rows)
        os.replace(temp_path, dst)
    finally:
        temp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    bench = sub.add_parser('bench', help='run paired synthetic benchmark')
    bench.add_argument('--out', type=Path, required=True)
    for name, default in asdict(Config()).items():
        bench.add_argument('--' + name.replace('_', '-'), type=type(default), default=default)
    fill = sub.add_parser('fill', help='fill bracketed blank values in a time,value CSV')
    fill.add_argument('source', type=Path)
    fill.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'fill':
            fill_csv(args.source, args.output)
            print(args.output)
            return
        cfg = Config(**{field: getattr(args, field) for field in asdict(Config())})
        records = simulate(cfg)
        result = summarize(records, cfg)
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out / 'trials.csv', list(records[0]), records)
        (args.out / 'summary.json').write_text(
            json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(json.dumps(result['primary'], ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()
